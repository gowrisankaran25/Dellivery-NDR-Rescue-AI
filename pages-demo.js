const conversations = [
  {
    id: 'demo-1001',
    awb: 'DEMO-1001',
    customer_name: 'Asha Example',
    language: 'en',
    status: 'active',
    outcome: null,
    messages: [{ sender: 'agent', text: 'Hi Asha, this is a demo message about shipment DEMO-1001. Would you like to reschedule delivery?' }],
    events: [{ event_type: 'demo_conversation', detail: 'Fictional sample conversation' }]
  },
  {
    id: 'demo-1002',
    awb: 'DEMO-1002',
    customer_name: 'Ravi Sample',
    language: 'en',
    status: 'resolved',
    outcome: 'reattempt_scheduled',
    messages: [{ sender: 'agent', text: 'Demo delivery reattempt scheduled. No shipment system was contacted.' }],
    events: [{ event_type: 'demo_outcome', detail: 'Simulated reattempt; no TMS write was made' }]
  }
];

let currentConversationId = null;

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>"']/g, character => ({
    '&': '&amp;',
    '<': '&lt;',
    '>': '&gt;',
    '"': '&quot;',
    "'": '&#39;'
  }[character]));
}

function addEvent(conversation, type, detail) {
  conversation.events.push({
    event_type: type,
    detail,
    created_at: new Date().toLocaleString()
  });
}

function renderMessages(conversation) {
  const box = document.getElementById('chatbox');
  box.replaceChildren();
  for (const message of conversation.messages) {
    const bubble = document.createElement('div');
    bubble.className = `bubble ${message.sender === 'customer' ? 'customer' : 'agent'}`;
    bubble.textContent = message.text;
    box.appendChild(bubble);
  }
  box.scrollTop = box.scrollHeight;
}

function loadConversations() {
  const rows = document.getElementById('rows');
  rows.innerHTML = conversations.map(conversation => `
    <tr>
      <td>${escapeHtml(conversation.awb)}</td>
      <td>${escapeHtml(conversation.customer_name)}</td>
      <td>${escapeHtml(conversation.language)}</td>
      <td>${escapeHtml(conversation.status.replace('_', ' '))}</td>
      <td>${escapeHtml(conversation.outcome || 'Pending')}</td>
      <td><button onclick="selectConversation('${conversation.id}')">Open</button></td>
    </tr>
  `).join('');
}

function loadTimeline(conversation) {
  const events = document.getElementById('events');
  events.replaceChildren();
  for (const item of conversation.events) {
    const event = document.createElement('div');
    event.className = 'event';
    const title = document.createElement('b');
    title.textContent = item.event_type;
    const detail = document.createElement('div');
    detail.textContent = item.detail;
    event.append(title, detail);
    if (item.created_at) {
      const time = document.createElement('small');
      time.textContent = item.created_at;
      event.appendChild(time);
    }
    events.appendChild(event);
  }
}

function selectConversation(id) {
  const conversation = conversations.find(item => item.id === id);
  if (!conversation) return;
  currentConversationId = id;
  document.getElementById('awb').value = conversation.awb;
  renderMessages(conversation);
  loadTimeline(conversation);
}

function refresh() {
  const resolved = conversations.filter(item => item.status === 'resolved').length;
  document.getElementById('contacted').textContent = conversations.length;
  document.getElementById('resolved').textContent = resolved;
  document.getElementById('rate').textContent = conversations.length
    ? `${Math.round((resolved / conversations.length) * 100)}%`
    : '0%';
  loadConversations();
}

function startChat() {
  const awb = document.getElementById('awb').value.trim();
  if (!awb) {
    alert('Enter a demo shipment ID.');
    return;
  }

  const conversation = {
    id: `demo-${Date.now()}`,
    awb,
    customer_name: 'Demo Customer',
    language: 'en',
    status: 'active',
    outcome: null,
    messages: [{
      sender: 'agent',
      text: `Hi, this is a demo message about shipment ${awb}. Would you like to reschedule delivery?`
    }],
    events: []
  };
  addEvent(conversation, 'demo_conversation', 'Fictional conversation created in this browser');
  conversations.unshift(conversation);
  currentConversationId = conversation.id;
  renderMessages(conversation);
  loadTimeline(conversation);
  refresh();
}

function simulatedReply(text, conversation) {
  const message = text.toLowerCase();
  if (/\b(stop|unsubscribe)\b/.test(message)) {
    conversation.status = 'closed';
    conversation.outcome = 'opt_out';
    return 'Demo: opt-out recorded in this browser only. No TMS request was made.';
  }
  if (/\b(refuse|return to sender|did not order)\b/.test(message)) {
    conversation.status = 'closed';
    conversation.outcome = 'rto_confirmed';
    return 'Demo: refusal recorded in this browser only. No shipment was returned.';
  }
  if (/\b(reschedule|tomorrow|deliver)\b/.test(message)) {
    conversation.status = 'resolved';
    conversation.outcome = 'reattempt_scheduled';
    return 'Demo: delivery reattempt simulated. No date was sent to a carrier.';
  }
  if (/\b(address|pincode|pin code)\b/.test(message)) {
    return 'Demo only: address details are not validated or sent anywhere.';
  }
  if (/\b(prepaid|pre-pay|pay online)\b/.test(message)) {
    return 'Demo only: payment mode is not changed. No payment system is connected.';
  }
  return 'This is a browser-only demo. Try “reschedule tomorrow”, “refuse delivery”, or “STOP”.';
}

function sendMessage() {
  const conversation = conversations.find(item => item.id === currentConversationId);
  if (!conversation) {
    alert('Open or start a demo conversation first.');
    return;
  }
  const input = document.getElementById('message');
  const text = input.value.trim();
  if (!text) return;
  input.value = '';

  conversation.messages.push({ sender: 'customer', text });
  const reply = simulatedReply(text, conversation);
  conversation.messages.push({ sender: 'agent', text: reply });
  addEvent(conversation, 'demo_message', 'Simulated in browser; no backend request was made');
  renderMessages(conversation);
  loadTimeline(conversation);
  refresh();
}

refresh();
selectConversation(conversations[0].id);
