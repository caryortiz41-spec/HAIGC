(() => {
  "use strict";
  const list = document.getElementById("watch-list"), status = document.getElementById("watch-status");
  const filters = document.getElementById("watch-filters"), more = document.getElementById("watch-more");
  let items = [], category = "All", count = 6;
  const categories = ["All","Governance","Safety","Ethics & rights","Employment","Research & technology"];
  const el = (tag, text, cls) => {const node = document.createElement(tag);if(text)node.textContent=text;if(cls)node.className=cls;return node;};
  function formatDate(s){if(!/^\d{4}-\d{2}-\d{2}/.test(s||""))return "";return new Date(s.slice(0,10)+"T12:00:00Z").toLocaleDateString("en-US",{month:"short",day:"numeric",year:"numeric",timeZone:"UTC"});}
  function valid(row){try{return row && typeof row.title==="string" && typeof row.source==="string" && typeof row.date==="string" && categories.includes(row.category) && new URL(row.url).protocol==="https:";}catch{return false;}}
  function render(){
    const chosen = items.filter(x=>category==="All"||x.category===category);
    list.replaceChildren();
    if (!chosen.length) list.append(el("p","No headlines in this category yet. Try another topic.","legal"));
    chosen.slice(0,count).forEach(row=>{
      const card=el("article","","news-card");const meta=el("div",row.source+" · "+formatDate(row.date),"news-meta");
      const label=el("span",row.category,"news-tag");const heading=el("h3");const a=el("a",row.title);a.href=row.url; a.rel="noopener noreferrer";heading.append(a);
      card.append(meta,heading,label);list.append(card);
    });
    more.hidden = chosen.length<=count;
    filters.querySelectorAll("button").forEach(b=>b.setAttribute("aria-pressed",String(b.dataset.category===category)));
  }
  for(const name of categories){const b=el("button",name,"news-filter");b.type="button";b.dataset.category=name;b.addEventListener("click",()=>{category=name;count=6;render();});filters.append(b);}
  more.addEventListener("click",()=>{count+=6;render();});
  async function get(url){const r=await fetch(url,{cache:"no-store"});if(!r.ok)throw new Error("Feed unavailable");return r.json();}
  async function load(){
    const paths=["https://raw.githubusercontent.com/caryortiz41-spec/HAIGC/main/docs/news.json?t="+Math.floor(Date.now()/900000),"news.json"];
    for(const path of paths){try{const d=await get(path);if(!Array.isArray(d.items))continue;const unique=new Map();for(const row of d.items.filter(valid)){if(/\bgift guide\b|\bis hiring\b/i.test(row.title))continue;const url=new URL(row.url);const key=url.hostname.replace(/^www\./,"")+url.pathname.replace(/\/+$/,"");const prior=unique.get(key);if(!prior||prior.category==="Research & technology"&&row.category!=="Research & technology")unique.set(key,row);}items=[...unique.values()];if(!items.length)continue;status.textContent=(d.mode==="RSS refresh"?"Feed refreshed":"Editorial starter")+" · "+formatDate(d.updated)+(d.mode==="RSS refresh"&&d.sources_ok<d.sources_total?" · Some sources unavailable":"");render();return;}catch{}}
    status.textContent="Headlines are temporarily unavailable. You can still visit the sources below.";
    render();
  }
  load();
  const form=document.getElementById("community-form");
  form.addEventListener("submit",e=>{
    e.preventDefault();const data=new FormData(form);
    const title="[Discussion] "+String(data.get("topic")).trim();
    const body="Category: "+data.get("category")+"\n\n"+String(data.get("message")).trim()+"\n\nSubmitted through the HAIGC community page.";
    const url=new URL("https://github.com/caryortiz41-spec/HAIGC/issues/new");
    url.searchParams.set("title",title);url.searchParams.set("body",body);location.assign(url.href);
  });
})();