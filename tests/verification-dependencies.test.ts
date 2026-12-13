import {test} from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,writeFileSync,symlinkSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
// @ts-ignore plain ESM module
import {installedDependencyHash,workspaceInputHash,compilerInputHash} from '../sidecar/verification.mjs';
function fixture() {
  const root=mkdtempSync(join(tmpdir(),'verify-dependencies-'));
  mkdirSync(join(root,'node_modules/types'),{recursive:true});
  writeFileSync(join(root,'node_modules/types/package.json'),'{"types":"index.d.ts"}');
  writeFileSync(join(root,'node_modules/types/index.d.ts'),'declare const value: string;');
  return root;
}
test('installed declarations, package metadata and JS bytes are complete deterministic inputs',()=>{
  const root=fixture();
  try {
    const initial=installedDependencyHash(root);
    assert.equal(installedDependencyHash(root),initial);
    writeFileSync(join(root,'node_modules/types/index.d.ts'),'declare const value: number;');
    const changed=installedDependencyHash(root); assert.notEqual(changed,initial);
    writeFileSync(join(root,'node_modules/types/package.json'),'{"types":"other.d.ts"}');
    const metadata=installedDependencyHash(root); assert.notEqual(metadata,changed);
    writeFileSync(join(root,'node_modules/types/runtime.js'),'exports.value=1;');
    assert.notEqual(installedDependencyHash(root),metadata);
    const runtime=installedDependencyHash(root);
    mkdirSync(join(root,'node_modules/types/bin'));
    writeFileSync(join(root,'node_modules/types/bin/tsc'),'require("../runtime.js");');
    assert.notEqual(installedDependencyHash(root),runtime,'extensionless compiler launchers are inputs');
  } finally {rmSync(root,{recursive:true,force:true});}
});
test('dependency symlinks and workspace symlinks fail closed without following external bytes',()=>{
  const root=fixture(), outside=mkdtempSync(join(tmpdir(),'verify-outside-'));
  try {
    writeFileSync(join(outside,'external.d.ts'),'external data');
    symlinkSync(join(outside,'external.d.ts'),join(root,'node_modules/types/link.d.ts'));
    assert.throws(()=>installedDependencyHash(root),/symlink_dependency/);
    symlinkSync(join(outside,'external.d.ts'),join(root,'tracked.ts'));
    assert.throws(()=>workspaceInputHash(root,['tracked.ts']),/symlink_workspace_input/);
    symlinkSync(outside,join(root,'linked-dir'));
    assert.throws(()=>workspaceInputHash(root,['linked-dir/external.d.ts']),/symlink_workspace_input/);
    assert.throws(()=>workspaceInputHash(root,['../outside']),/invalid_workspace_input/);
  } finally {rmSync(root,{recursive:true,force:true});rmSync(outside,{recursive:true,force:true});}
});

function compilerFixture() {
  const root=mkdtempSync(join(tmpdir(),'verify-compiler-'));
  mkdirSync(join(root,'src/artifacts'),{recursive:true});
  writeFileSync(join(root,'tsconfig.json'),JSON.stringify({compilerOptions:{noLib:true,types:[]},include:['src/**/*.ts']}));
  writeFileSync(join(root,'src/main.ts'),'export const value = 1;');
  return root;
}
test('compiler identity includes ignored sources and inherited config bytes',()=>{
  const root=compilerFixture();
  try {
    const initial=compilerInputHash(root);
    writeFileSync(join(root,'src/artifacts/ignored.ts'),'export const ignored: string = 1;');
    const ignored=compilerInputHash(root); assert.notEqual(ignored,initial);
    writeFileSync(join(root,'base.json'),JSON.stringify({compilerOptions:{strict:true}}));
    writeFileSync(join(root,'tsconfig.json'),JSON.stringify({extends:'./base.json',compilerOptions:{noLib:true,types:[]},include:['src/**/*.ts']}));
    const inherited=compilerInputHash(root);
    writeFileSync(join(root,'base.json'),JSON.stringify({compilerOptions:{strict:false}}));
    assert.notEqual(compilerInputHash(root),inherited);
  } finally {rmSync(root,{recursive:true,force:true});}
});
test('compiler config and imports outside checkout fail closed',()=>{
  const root=compilerFixture(), outside=mkdtempSync(join(tmpdir(),'verify-compiler-outside-'));
  try {
    writeFileSync(join(outside,'external.ts'),'export const external = 1;');
    writeFileSync(join(root,'src/main.ts'),`import '${join(outside,'external')}';`);
    assert.throws(()=>compilerInputHash(root),/outside_compiler_input/);
    writeFileSync(join(root,'src/main.ts'),'export const value = 1;');
    writeFileSync(join(outside,'base.json'),'{}');
    writeFileSync(join(root,'tsconfig.json'),JSON.stringify({extends:join(outside,'base.json')}));
    assert.throws(()=>compilerInputHash(root),/outside_compiler_input/);
  } finally {rmSync(root,{recursive:true,force:true});rmSync(outside,{recursive:true,force:true});}
});

test('compiler-resolved symlink inputs fail closed',()=>{
  const root=compilerFixture(), outside=mkdtempSync(join(tmpdir(),'verify-compiler-link-'));
  try {
    writeFileSync(join(outside,'external.ts'),'export const external = 1;');
    symlinkSync(join(outside,'external.ts'),join(root,'src/linked.ts'));
    assert.throws(()=>compilerInputHash(root),/symlink_compiler_input/);
  } finally {rmSync(root,{recursive:true,force:true});rmSync(outside,{recursive:true,force:true});}
});
