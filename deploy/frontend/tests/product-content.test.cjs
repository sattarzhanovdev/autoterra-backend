const {test}=require('node:test');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {JSDOM}=require('jsdom');
const script=fs.readFileSync(path.join(__dirname,'../api.js'),'utf8');

async function productPage(t, overrides={}) {
  const product={id:'42',sku:'TAPE-1',name:'Лента Mirka',brand:'Mirka',category:'Расходники',
    description:'Описание ленты\nПрименение',images:['https://autoterra.shop/api/product-photos/example.webp'],
    price:100,quantity:10,status:'inStock',...overrides};
  const dom=new JSDOM('<h1 class="pagehead__title"></h1><div data-api-product></div>',
    {url:'https://avtoterraplus.ru/product.html?id=42&sku=TAPE-1&utm_source=test',runScripts:'outside-only'});
  t.after(()=>dom.window.close());
  dom.window.ATCMS={ready:fn=>fn()};
  dom.window.fetch=async()=>({ok:true,status:200,text:async()=>JSON.stringify({results:[product]})});
  dom.window.eval(script);
  await new Promise(resolve=>setImmediate(resolve));
  return dom.window.document;
}

test('manual description, uploaded photo, SEO fields and structured product appear',async t=>{
  const doc=await productPage(t,{seoTitle:'Купить ленту — Автотерра',seoDescription:'Особое описание для поиска'});
  assert.equal(doc.title,'Купить ленту — Автотерра');
  assert.equal(doc.querySelector('meta[name="description"]').content,'Особое описание для поиска');
  assert.equal(doc.querySelector('meta[property="og:title"]').content,doc.title);
  assert.match(doc.querySelector('[data-api-product]').textContent,/Описание ленты/);
  assert.ok(doc.querySelector('img[src*="product-photos"]'));
  assert.equal(doc.querySelector('link[rel="canonical"]').href,'https://avtoterraplus.ru/product.html?id=42&sku=TAPE-1');
  const schema=JSON.parse(doc.querySelector('#at-product-schema').textContent);
  assert.equal(schema['@type'],'Product');
  assert.equal(schema.brand.name,'Mirka');
  assert.equal(schema.description,'Описание ленты\nПрименение');
  assert.equal(schema.offers,undefined); // Personalized prices never enter public metadata.
});

test('description remains plain text and metadata handles script-like input safely',async t=>{
  const doc=await productPage(t,{description:'</script><img src=x onerror=alert(1)>',brand:'',images:[]});
  assert.equal(doc.querySelector('[onerror]'),null);
  assert.match(doc.querySelector('[data-api-product]').textContent,/<img src=x/);
  assert.equal(JSON.parse(doc.querySelector('#at-product-schema').textContent).brand,undefined);
  assert.match(doc.title,/Лента Mirka/);
});
