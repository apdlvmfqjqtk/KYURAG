// 호스트 페이지와 CSS, DOM, 저장 공간을 분리한다.
;(() => {
  if (document.getElementById('kyurag-widget')) return
  const host = document.createElement('div')
  host.id = 'kyurag-widget'
  const root = host.attachShadow({ mode: 'open' })
  const origin = new URL('../', document.currentScript.src).href
  root.innerHTML = `
    <style>
      :host{position:fixed;z-index:99999;right:18px;bottom:18px}
      button{display:grid;place-items:center;cursor:pointer;width:54px;height:54px;border-radius:50%;border:1px solid #e0e6e1;background:white;color:#00835f;box-shadow:0 4px 22px #15271c29;font:26px sans-serif;margin-left:auto}
      iframe{display:block;width:min(425px,calc(100vw - 36px));height:min(710px,calc(100dvh - 108px));margin-bottom:12px;background:white;border:1px solid #e0e6e1;border-radius:20px;box-shadow:0 8px 32px #15271c24}
      [hidden]{display:none}
    </style>
    <iframe hidden title="건양대 공지 도우미" referrerpolicy="no-referrer"></iframe>
    <button aria-label="공지 도우미 열기" aria-expanded="false"></button>`
  const frame = root.querySelector('iframe')
  const button = root.querySelector('button')
  const logo = document.createElement('img')
  logo.src = origin + 'static/mark.svg'
  logo.alt = ''
  logo.width = 34
  button.append(logo)
  button.onclick = () => {
    if (!frame.src) frame.src = origin
    frame.hidden = !frame.hidden
    button.replaceChildren(frame.hidden ? logo : '×')
    button.ariaLabel = frame.hidden ? '공지 도우미 열기' : '공지 도우미 닫기'
    button.setAttribute('aria-expanded', String(!frame.hidden))
  }
  document.body.append(host)
})()
