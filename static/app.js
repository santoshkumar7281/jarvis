const chatEl = document.getElementById('chat')
const form = document.getElementById('inputForm')
const input = document.getElementById('messageInput')
const micBtn = document.getElementById('micBtn')
const sendBtn = document.getElementById('sendBtn')
const voiceToggle = document.getElementById('voiceToggle')
const liveToggle = document.getElementById('liveToggle')
const clearBtn = document.getElementById('clearBtn')
const stopBtn = document.getElementById('stopBtn')

let recognition = null
if (window.SpeechRecognition || window.webkitSpeechRecognition) {
  const Rec = window.SpeechRecognition || window.webkitSpeechRecognition
  recognition = new Rec()
  recognition.lang = 'en-US'
  recognition.interimResults = false
}

function appendMessage(text, cls='assistant'){
  const el = document.createElement('div')
  el.className = 'msg ' + (cls === 'user' ? 'user' : 'assistant')
  el.textContent = text
  chatEl.appendChild(el)
  chatEl.scrollTop = chatEl.scrollHeight
}

async function sendMessage(msg){
  appendMessage(msg, 'user')
  appendMessage('Jarvis is typing...', 'assistant')
  try{
    let res
    if(liveToggle.checked){
      res = await fetch('/api/search', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({q:msg})})
    }
    if(!liveToggle.checked || !res || res.status !== 200){
      res = await fetch('/api/chat', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:msg})})
    }
    const data = await res.json()
    // remove 'typing' message
    const last = chatEl.querySelectorAll('.assistant')
    if(last.length) last[last.length-1].remove()
    const reply = data.reply || data.error || 'No reply'
    appendMessage(reply, 'assistant')

    if(voiceToggle.checked){
      // use Web Speech API for browser TTS (more reliable than server-side for most setups)
      const ut = new SpeechSynthesisUtterance(reply)
      ut.lang = 'en-US'
      ut.rate = 1
      ut.onstart = ()=> console.log('speech start')
      ut.onend = ()=> console.log('speech end')
      speechSynthesis.speak(ut)
    }
  }catch(e){
    appendMessage('Error: ' + e.message, 'assistant')
  }
}

form.addEventListener('submit', e=>{
  e.preventDefault()
  const v = input.value.trim()
  if(!v) return
  input.value = ''
  sendMessage(v)
})

micBtn.addEventListener('click', ()=>{
  if(!recognition){
    alert('Speech recognition not supported in this browser')
    return
  }
  recognition.start()
})

if(recognition){
  recognition.onresult = (ev)=>{
    const text = ev.results[0][0].transcript
    input.value = text
    sendMessage(text)
  }
  recognition.onerror = (ev)=>{console.error(ev)}
}

clearBtn.addEventListener('click', ()=>{chatEl.innerHTML = ''})

stopBtn.addEventListener('click', async ()=>{
  // cancel browser TTS
  try{ speechSynthesis.cancel() }catch(e){}
  // notify server to stop any local TTS or actions
  try{
    await fetch('/api/stop', {method:'POST'})
  }catch(e){ console.warn('stop request failed', e) }
})

// small welcome
appendMessage('Hello, I am Jarvis. Ask me anything!', 'assistant')
