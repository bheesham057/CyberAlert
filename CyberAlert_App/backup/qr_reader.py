"""QR from CAMERA and from a PHOTO.

Android : Google ML Kit (code scanner UI for camera, barcode-scanning for photos) through pyjnius.
          Needs Google Play services on the phone. No camera permission needed for the scanner UI.
PC      : OpenCV (pip install opencv-python). Camera window + file dialog, for testing.

All callbacks are delivered on the Kivy thread:  on_result(text)  /  on_error(message)
"""
import threading
import time

from kivy.clock import Clock
from kivy.utils import platform

PICK_REQUEST = 4242
_keep = []          # keep Java listeners alive (avoid garbage collection)


def _ok(cb, text):
    Clock.schedule_once(lambda dt: cb(text))


def _err(cb, msg):
    Clock.schedule_once(lambda dt: cb(msg))


# ====================================================================== ANDROID
_classes = {}


def _listener_classes():
    if not _classes:
        from jnius import PythonJavaClass, java_method

        class OnSuccess(PythonJavaClass):
            __javainterfaces__ = ["com/google/android/gms/tasks/OnSuccessListener"]
            __javacontext__ = "app"

            def __init__(self, fn):
                super().__init__()
                self.fn = fn

            @java_method("(Ljava/lang/Object;)V")
            def onSuccess(self, result):
                try:
                    self.fn(result)
                except Exception as e:
                    print("QR onSuccess error:", e)

        class OnFailure(PythonJavaClass):
            __javainterfaces__ = ["com/google/android/gms/tasks/OnFailureListener"]
            __javacontext__ = "app"

            def __init__(self, fn):
                super().__init__()
                self.fn = fn

            @java_method("(Ljava/lang/Exception;)V")
            def onFailure(self, exc):
                try:
                    self.fn(exc)
                except Exception as e:
                    print("QR onFailure error:", e)

        _classes["ok"], _classes["fail"] = OnSuccess, OnFailure
    return _classes["ok"], _classes["fail"]


def _android_activity():
    from jnius import autoclass
    return autoclass("org.kivy.android.PythonActivity").mActivity


def _android_camera(on_result, on_error):
    try:
        from jnius import autoclass, cast
        OnSuccess, OnFailure = _listener_classes()
        Scanning = autoclass("com.google.mlkit.vision.codescanner.GmsBarcodeScanning")
        client = Scanning.getClient(_android_activity())
        task = client.startScan()

        def ok(result):
            barcode = cast("com.google.mlkit.vision.barcode.common.Barcode", result)
            value = barcode.getRawValue()
            if value:
                _ok(on_result, str(value))
            else:
                _err(on_error, "QR has no readable text")

        def fail(exc):
            _err(on_error, "Scan cancelled or camera unavailable")

        s, f = OnSuccess(ok), OnFailure(fail)
        _keep.extend([s, f])
        task.addOnSuccessListener(s)
        task.addOnFailureListener(f)
    except Exception as e:
        _err(on_error, f"Camera scanner error: {e}")


def _android_decode_uri(uri, on_result, on_error):
    try:
        from jnius import autoclass, cast
        OnSuccess, OnFailure = _listener_classes()
        InputImage = autoclass("com.google.mlkit.vision.common.InputImage")
        BarcodeScanning = autoclass("com.google.mlkit.vision.barcode.BarcodeScanning")
        image = InputImage.fromFilePath(_android_activity(), uri)
        task = BarcodeScanning.getClient().process(image)

        def ok(result):
            items = cast("java.util.List", result)
            if items.size() == 0:
                _err(on_error, "No QR code found in this photo")
                return
            barcode = cast("com.google.mlkit.vision.barcode.common.Barcode", items.get(0))
            value = barcode.getRawValue()
            if value:
                _ok(on_result, str(value))
            else:
                _err(on_error, "QR has no readable text")

        def fail(exc):
            _err(on_error, "Could not read this photo")

        s, f = OnSuccess(ok), OnFailure(fail)
        _keep.extend([s, f])
        task.addOnSuccessListener(s)
        task.addOnFailureListener(f)
    except Exception as e:
        _err(on_error, f"Photo decode error: {e}")


def _android_pick(on_result, on_error):
    try:
        from android import activity as android_activity
        from jnius import autoclass
        Intent = autoclass("android.content.Intent")
        intent = Intent(Intent.ACTION_GET_CONTENT)
        intent.setType("image/*")
        intent.addCategory(Intent.CATEGORY_OPENABLE)

        def handler(request_code, result_code, data):
            if request_code != PICK_REQUEST:
                return
            android_activity.unbind(on_activity_result=handler)
            if result_code != -1 or data is None:       # -1 == RESULT_OK
                _err(on_error, "No photo selected")
                return
            _android_decode_uri(data.getData(), on_result, on_error)

        android_activity.bind(on_activity_result=handler)
        _android_activity().startActivityForResult(
            Intent.createChooser(intent, "Select QR photo"), PICK_REQUEST)
    except Exception as e:
        _err(on_error, f"Photo picker error: {e}")


# ====================================================================== PC (testing)
def _cv_missing_message(exc):
    """Show the REAL import error (it may be numpy / a DLL, not a missing opencv)."""
    import sys
    print("QR: import failed:", repr(exc))
    print("QR: this Python is:", sys.executable)
    print("QR: fix with:  \"%s\" -m pip install opencv-python numpy" % sys.executable)
    return f"OpenCV import failed: {exc}"


def _cv_decode(path):
    import cv2
    import numpy as np
    img = cv2.imdecode(np.fromfile(path, dtype=np.uint8), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError("Cannot read this image")
    text, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
    return text


def _desktop_pick(on_result, on_error):
    def run():
        try:
            import tkinter as tk
            from tkinter import filedialog
            root = tk.Tk()
            root.withdraw()
            root.attributes("-topmost", True)
            path = filedialog.askopenfilename(
                title="Select QR photo",
                filetypes=[("Images", "*.png *.jpg *.jpeg *.bmp *.webp")])
            root.destroy()
        except Exception as e:
            _err(on_error, f"File dialog error: {e}")
            return
        if not path:
            _err(on_error, "No photo selected")
            return
        try:
            text = _cv_decode(path)
        except ImportError as e:
            _err(on_error, _cv_missing_message(e))
            return
        except Exception as e:
            _err(on_error, str(e))
            return
        if text:
            _ok(on_result, text)
        else:
            _err(on_error, "No QR code found in this photo")
    threading.Thread(target=run, daemon=True).start()


def _desktop_camera(on_result, on_error):
    def run():
        try:
            import cv2
        except ImportError as e:
            _err(on_error, _cv_missing_message(e))
            return
        cap = cv2.VideoCapture(0)
        if not cap.isOpened():
            _err(on_error, "No camera found")
            return
        detector = cv2.QRCodeDetector()
        found, end = "", time.time() + 25
        while time.time() < end:
            ok, frame = cap.read()
            if not ok:
                break
            text, _, _ = detector.detectAndDecode(frame)
            if text:
                found = text
                break
            try:
                cv2.imshow("CyberAlert - show QR code (press Q to cancel)", frame)
                if cv2.waitKey(1) & 0xFF == ord("q"):
                    break
            except cv2.error:
                pass
        cap.release()
        try:
            cv2.destroyAllWindows()
        except cv2.error:
            pass
        if found:
            _ok(on_result, found)
        else:
            _err(on_error, "No QR code detected")
    threading.Thread(target=run, daemon=True).start()


# ====================================================================== public API
def scan_camera(on_result, on_error):
    (_android_camera if platform == "android" else _desktop_camera)(on_result, on_error)


def scan_photo(on_result, on_error):
    (_android_pick if platform == "android" else _desktop_pick)(on_result, on_error)