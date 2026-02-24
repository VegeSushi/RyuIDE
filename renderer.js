const path = require('path');
const fs = require('fs');
const os = require('os');
const { execFile } = require('child_process');

const readBtn = document.getElementById('readBtn');
const writeBtn = document.getElementById('writeBtn');
const runBtn = document.getElementById('runBtn');
const editor = document.getElementById('editor');
const output = document.getElementById('output');

const python = 'python'; // auto-detect handled by ryuf.py
const script = path.join(__dirname, 'ryuf.py');

function runPython(action, filePath = null, callback = null) {
  const args = [script, action];
  if (filePath) args.push('--file', filePath);

  const proc = execFile(python, args);

  let fullOutput = '';
  proc.stdout.on('data', (data) => {
    output.textContent += data.toString();
    fullOutput += data.toString();
  });

  proc.stderr.on('data', (data) => {
    output.textContent += `Error: ${data}`;
  });

  proc.on('close', (code) => {
    output.textContent += `Process exited with code ${code}\n`;
    if (callback) callback(fullOutput);
  });
}

writeBtn.addEventListener('click', () => {
  const code = editor.value;
  const tmpFilePath = path.join(os.tmpdir(), 'ryuf_temp.tcl');
  fs.writeFileSync(tmpFilePath, code, 'utf-8');
  runPython('write', tmpFilePath);
});

runBtn.addEventListener('click', () => runPython('run'));