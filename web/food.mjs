const $ = id => document.getElementById('food-' + id)
const node = (tag, text, css) => {
  const el = document.createElement(tag)
  if (text != null) el.textContent = text
  if (css) el.className = css
  return el
}
const params = new URLSearchParams(location.search)
function link(state) {
  const url = new URL(location.href)
  url.search = new URLSearchParams(state)
  url.hash = 'food'
  $('link').href = url.href
}

const code = row => row.sample.split('-')[1]
const round = row => row.sample.split('-')[0] + ' · ' + row.city
const label = row => ({HH04:'Bananas',GG17:'Plain potato chips'})[code(row)] || row.name
const display = row => row.value === null ? 'Below detection' : row.value.toLocaleString('en-CA', {maximumFractionDigits:2}) + ' Bq/kg'
function pairs(rows,a,b) {
  const matched = new Map()
  for (const row of rows) {
    if (![a,b].includes(code(row))) continue
    const id = round(row)
    if (!matched.has(id)) matched.set(id,[])
    matched.get(id)[code(row) === a ? 0 : 1] = row
  }
  return [...matched.values()].filter(p => p[0] && p[1]).sort((x,y)=> round(x[0]).localeCompare(round(y[0])))
}
function start({rows,defaults}) {
  const rounds = new Map()
  for (const row of rows) {
    if (!rounds.has(round(row))) rounds.set(round(row),[])
    rounds.get(round(row)).push(row)
  }
  for (const id of [...rounds.keys()].sort()) {
    if (rounds.get(id).length > 1) $('round').add(new Option(id,id))
  }
  const choose = (list,key) => {
    if ([...list.options].some(o=>o.value===key)) list.value = key
  }
  choose($('round'), round(rows.find(r=>r.city===defaults.city) || rows[0]))
  choose($('round'), params.get('round'))
  const selected = s => rounds.get($('round').value).find(r => code(r)===$(s).value)
  function menu(a,b) {
    const foods = rounds.get($('round').value).slice().sort((x,y)=>label(x).localeCompare(label(y)))
    for (const s of ['a','b']) {
      $(s).replaceChildren(...foods.map(r=>new Option(label(r)+' · '+code(r),code(r))))
    }
    choose($('a'),a)
    choose($('b'),b)
    reset('a')
  }
  function reset(changed) {
    if ($('a').value === $('b').value) {
      const other = changed === 'a' ? $('b') : $('a')
      other.selectedIndex = other.selectedIndex ? 0 : 1
    }
    for (const s of ['a','b']) {
      const item = selected(s), id = code(item), btn = $('vote-'+s)
      const svg = document.createElementNS('http://www.w3.org/2000/svg','svg')
      svg.setAttribute('viewBox','0 0 102 74')
      const use = document.createElementNS(svg.namespaceURI,'use')
      use.setAttribute('href','#food-'+(['HH04','GG17'].includes(id) ? id : 'pack'))
      svg.append(use)
      btn.querySelector('.food-art').replaceChildren(svg)
      btn.querySelector('strong').textContent = s.toUpperCase() + ' · ' + label(item)
      btn.lastElementChild.textContent = '1 kg'
      btn.setAttribute('aria-pressed','false')
    }
    $('result').textContent = 'Which one would you pick?'
    $('pairs').replaceChildren()
    $('evidence').textContent = ['a','b'].map(s=>{
      const r=selected(s)
      return r.sample+' · row '+r.row+' · '+r.operator+' '+(r.value ?? 'below detection')+
        ' Bq/kg · LOD '+(r.lod||'—')+' · MDL '+(r.mdl||'—')
    }).join(' / ')
    link({round:$('round').value,first:$('a').value,second:$('b').value})
  }
  function reveal(vote) {
    const [a,b] = ['a','b'].map(selected)
    const all = pairs(rows,code(a),code(b))
    const known = all.filter(p=>p.every(r=>r.value!==null))
    let result = 'Below detection. This pair cannot be scored.'
    if (a.value!==null && b.value!==null) {
      const winner = a.value>b.value ? a : b
      const wins = known.filter(p=>p[Number(winner===b)].value>p[Number(winner===a)].value).length
      result = a.value===b.value ? 'A tie in this round.' :
        (vote ? (selected(vote)===winner?'You got it! ':'Surprise! ') : '') +
        label(winner)+' came out higher in '+wins+' of '+known.length+' measured pairs.'
    }
    for (const s of ['a','b']) {
      const btn = $('vote-'+s)
      btn.lastElementChild.textContent = display(selected(s))
      btn.setAttribute('aria-pressed',String(s===vote))
    }
    $('result').textContent = result+' Choose another round below. All bars start at zero and share a scale.'
    const max = Math.max(...all.flat().map(r=>r.value||0),.00001)
    $('pairs').replaceChildren(...all.map(([x,y])=>{
      const button=node('button',round(x))
      button.setAttribute('aria-pressed',String(round(x)===$('round').value))
      for (const r of [x,y]) {
        const span=node('span',(r===x?'A':'B')+' · '+display(r))
        const bar=node('i')
        bar.style.width=(100*(r.value||0)/max)+'%'
        span.append(bar)
        button.append(span)
      }
      button.onclick=()=>{
        $('round').value=round(x)
        menu(code(x),code(y))
        reveal(null)
        $('pairs').querySelector('[aria-pressed=true]').focus({preventScroll:true})
      }
      return button
    }))
  }
  for (const s of ['a','b']) {
    $(s).onchange = () => reset(s)
    $('vote-'+s).onclick=()=>reveal(s)
  }
  $('round').onchange=()=>menu($('a').value,$('b').value)
  $('draw').onclick=()=>{
    const foods=rounds.get($('round').value).filter(x=>x.value!==null)
    if (foods.length < 2) {
      $('result').textContent='Choose a different city for a pair with two measured values.'
      return
    }
    const take=()=>code(foods.splice(Math.floor(Math.random()*foods.length),1)[0])
    menu(take(),take())
  }
  menu(params.get('first')||defaults.first,params.get('second')||defaults.second)
}

fetch(new URL('./food-2026-12-24.json', import.meta.url))
  .then(response => {
    if (!response.ok) throw Error('Could not load capture')
    return response.json()
  })
  .then(start)
  .catch(() => {
    $('error').hidden = false
    $('error').textContent = 'This capture could not load. Try reloading or open the publisher’s source below.'
  })
