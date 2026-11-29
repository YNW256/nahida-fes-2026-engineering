// 打包到指定目录，public 不整份拷（1.2 GB），打完换成指向工程 public 的软链接。
// 用法（在 05_动效工程 里跑）：node 本文件 入口.ts 输出目录
import {bundle} from '@remotion/bundler';
import fs from 'node:fs';
import path from 'node:path';
const [entry, out] = process.argv.slice(2);
const empty = path.join(path.dirname(path.resolve(out)), '_empty_public');
fs.mkdirSync(empty, {recursive: true});
const dir = await bundle({entryPoint: path.resolve(entry), outDir: path.resolve(out), publicDir: empty});
const pub = path.join(dir, 'public');
fs.rmSync(pub, {recursive: true, force: true});
fs.symlinkSync(path.resolve('public'), pub);
console.log('bundled', dir);
