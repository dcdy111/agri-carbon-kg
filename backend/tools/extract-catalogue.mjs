import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const src = path.join(__dirname, '../../frontend/src/data/catalogueData.js');
const dst = path.join(__dirname, '../src/main/resources/portal/catalogue-tree.json');
let code = fs.readFileSync(src, 'utf8');
code = code.replace(/export const catalogueData\s*=\s*/, 'var catalogueData = ');
const o = (0, eval)(code + '\n; catalogueData;');
fs.mkdirSync(path.dirname(dst), { recursive: true });
fs.writeFileSync(dst, JSON.stringify(o));
