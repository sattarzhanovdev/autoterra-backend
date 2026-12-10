const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {JSDOM}=require('jsdom');
const script=fs.readFileSync(path.join(__dirname,'../../../api/static/admin/product_sections.js'),'utf8');

test('category changes replace groups and clear a stale selection',async t=>{
  const dom=new JSDOM('<select id="id_category"><option>Герметики</option><option>Инструменты</option></select><select id="id_group_name"><option selected>Клеи и герметики</option></select>',{runScripts:'outside-only'});
  t.after(()=>dom.window.close());
  const {document,Event}=dom.window;
  const category=document.getElementById('id_category'), group=document.getElementById('id_group_name');
  group.dataset.categoryGroups=JSON.stringify({'Герметики':['Клеи и герметики'],'Инструменты':['Тележки инструментальные','Ключи, головки и оснастка']});
  dom.window.eval(script);
  await new Promise(resolve=>setImmediate(resolve));
  assert.equal(group.value,'Клеи и герметики');
  category.value='Инструменты'; category.dispatchEvent(new Event('change'));
  assert.equal(group.value,'');
  assert.deepEqual([...group.options].map(x=>x.value),['','Тележки инструментальные','Ключи, головки и оснастка']);
  group.value='Тележки инструментальные';
  category.value='Герметики'; category.dispatchEvent(new Event('change'));
  assert.equal(group.value,'');
  assert.equal(group.options.length,2);
});
