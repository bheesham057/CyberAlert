const fs = require('fs'), path = require('path');
const IGNORE = new Set(['node_modules', 'venv', '.git', '__pycache__', '_pycache_']);

function walk(dir, prefix = '') {
  const items = fs.readdirSync(dir, { withFileTypes: true })
    .filter(e => !IGNORE.has(e.name))
    .sort((a, b) => (b.isDirectory() - a.isDirectory()) || a.name.localeCompare(b.name));

  items.forEach((e, i) => {
    const last = i === items.length - 1;
    const full = path.join(dir, e.name);
    const empty = e.isDirectory() && fs.readdirSync(full).length === 0 ? ' (empty)' : '';
    console.log(prefix + (last ? '└── ' : '├── ') + e.name + (e.isDirectory() ? '/' : '') + empty);
    if (e.isDirectory()) walk(full, prefix + (last ? '    ' : '│   '));
  });
}

console.log(path.basename(process.cwd()) + '/');
walk(process.cwd());