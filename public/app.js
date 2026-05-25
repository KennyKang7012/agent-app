/* =============================================
   Agent × Skills — Frontend Application
   ============================================= */

(() => {
  'use strict';

  // ---------- DOM Elements ----------
  const $ = (sel) => document.querySelector(sel);
  const messagesEl = $('#messages');
  const chatContainer = $('#chatContainer');
  const messageInput = $('#messageInput');
  const sendBtn = $('#sendBtn');
  const skillsList = $('#skillsList');
  const statusDot = $('#statusDot');
  const statusText = $('#statusText');
  const sidebar = $('#sidebar');
  const sidebarToggle = $('#sidebarToggle');
  const menuBtn = $('#menuBtn');
  const overlay = $('#overlay');
  const clearChatBtn = $('#clearChatBtn');

  // ---------- State ----------
  let isStreaming = false;

  // ---------- Initialise ----------
  function init() {
    showWelcomeMessage();
    loadSkills();
    setupEventListeners();
    autoResizeTextarea();
  }

  // ---------- Event Listeners ----------
  function setupEventListeners() {
    // Send
    sendBtn.addEventListener('click', handleSend);
    messageInput.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        handleSend();
      }
    });

    // Auto-resize textarea
    messageInput.addEventListener('input', autoResizeTextarea);

    // Sidebar toggle
    sidebarToggle.addEventListener('click', () => {
      sidebar.classList.toggle('collapsed');
    });

    // Mobile menu
    menuBtn.addEventListener('click', () => {
      sidebar.classList.add('open');
      overlay.classList.add('active');
    });
    overlay.addEventListener('click', closeMobileMenu);

    // Clear chat
    clearChatBtn.addEventListener('click', () => {
      messagesEl.innerHTML = '';
      showWelcomeMessage();
    });
  }

  function closeMobileMenu() {
    sidebar.classList.remove('open');
    overlay.classList.remove('active');
  }

  function autoResizeTextarea() {
    messageInput.style.height = 'auto';
    messageInput.style.height = Math.min(messageInput.scrollHeight, 120) + 'px';
  }

  // ---------- Welcome Message ----------
  function showWelcomeMessage() {
    const welcome = document.createElement('div');
    welcome.className = 'welcome-message';
    welcome.innerHTML = `
      <div class="welcome-icon">⚡</div>
      <h2 class="welcome-title">歡迎使用 Agent × Skills</h2>
      <p class="welcome-subtitle">
        我是您的智慧助手，已載入多項技能來協助您完成各種任務。<br />
        請在下方輸入您的問題或指令，讓我們開始吧！
      </p>
    `;
    messagesEl.appendChild(welcome);
  }

  // ---------- Load Skills ----------
  async function loadSkills() {
    try {
      const res = await fetch('/api/skills');
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const skills = await res.json();

      setStatus('online', '已連線');
      renderSkills(skills);
    } catch (err) {
      console.error('Failed to load skills:', err);
      setStatus('error', '連線失敗');
      skillsList.innerHTML = `
        <div class="skills-error">
          ⚠️ 無法載入技能清單<br />
          <small>${escapeHtml(err.message)}</small>
        </div>
      `;
    }
  }

  function renderSkills(skills) {
    if (!skills || skills.length === 0) {
      skillsList.innerHTML = '<div class="skills-empty">尚未載入任何技能</div>';
      return;
    }

    const icons = ['🔧', '📊', '🌐', '📝', '🔍', '💡', '📁', '⚙️', '🧮', '🎯'];
    skillsList.innerHTML = skills
      .map((skill, i) => {
        const icon = icons[i % icons.length];
        const name = escapeHtml(skill.name || skill.skill_name || '未知技能');
        const desc = escapeHtml(skill.description || skill.desc || '');
        return `
          <div class="skill-card" style="animation-delay: ${i * 0.06}s">
            <div class="skill-icon">${icon}</div>
            <div class="skill-info">
              <div class="skill-name">${name}</div>
              ${desc ? `<div class="skill-desc">${desc}</div>` : ''}
            </div>
          </div>
        `;
      })
      .join('');
  }

  function setStatus(state, text) {
    statusDot.className = 'status-dot ' + state;
    statusText.textContent = text;
  }

  // ---------- Send Message ----------
  async function handleSend() {
    const text = messageInput.value.trim();
    if (!text || isStreaming) return;

    // Clear welcome message if present
    const welcome = messagesEl.querySelector('.welcome-message');
    if (welcome) welcome.remove();

    // Render user message
    appendUserMessage(text);
    messageInput.value = '';
    autoResizeTextarea();
    scrollToBottom();

    // Stream response
    isStreaming = true;
    sendBtn.disabled = true;
    await streamChat(text);
    isStreaming = false;
    sendBtn.disabled = false;
  }

  function appendUserMessage(text) {
    const time = formatTime();
    const el = document.createElement('div');
    el.className = 'message user';
    el.innerHTML = `
      <div class="message-avatar">👤</div>
      <div class="message-content">
        <div class="message-bubble">${escapeHtml(text)}</div>
        <div class="message-time">${time}</div>
      </div>
    `;
    messagesEl.appendChild(el);
  }

  // ---------- Stream Chat (SSE via POST fetch) ----------
  async function streamChat(userMessage) {
    let thinkingEl = null;
    let responseEl = null;
    let responseBubble = null;
    let responseText = '';

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage }),
      });

      if (!res.ok) {
        throw new Error(`伺服器錯誤 (${res.status})`);
      }

      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });

        // Parse SSE events from buffer
        const events = parseSSEBuffer(buffer);
        buffer = events.remaining;

        for (const event of events.parsed) {
          switch (event.type) {
            case 'thinking':
              thinkingEl = showThinking(event.data, thinkingEl);
              break;

            case 'skill_call':
              removeThinking(thinkingEl);
              thinkingEl = null;
              appendSkillCall(event.data);
              break;

            case 'skill_result':
              appendSkillResult(event.data);
              break;

            case 'response':
              removeThinking(thinkingEl);
              thinkingEl = null;
              // Accumulate response text (may come in chunks)
              const chunk = event.data.text || event.data.content || '';
              responseText += chunk;
              if (!responseEl) {
                const result = appendAgentMessage(responseText);
                responseEl = result.el;
                responseBubble = result.bubble;
              } else {
                responseBubble.innerHTML = renderMarkdown(responseText);
              }
              break;

            case 'error':
              removeThinking(thinkingEl);
              thinkingEl = null;
              appendError(event.data.message || event.data.error || '發生未知錯誤');
              break;

            default:
              console.warn('Unknown SSE event type:', event.type);
          }
          scrollToBottom();
        }
      }

      // Clean up any remaining thinking indicator
      removeThinking(thinkingEl);

    } catch (err) {
      console.error('Chat stream error:', err);
      removeThinking(thinkingEl);
      appendError(err.message || '連線中斷，請稍後再試');
      scrollToBottom();
    }
  }

  // ---------- SSE Parser ----------
  function parseSSEBuffer(buffer) {
    const parsed = [];
    const lines = buffer.split('\n');
    let currentEvent = null;
    let currentData = '';
    let lastCompleteIndex = -1;

    for (let i = 0; i < lines.length; i++) {
      const line = lines[i];

      if (line.startsWith('event: ')) {
        currentEvent = line.slice(7).trim();
      } else if (line.startsWith('data: ')) {
        currentData = line.slice(6);
      } else if (line === '' && currentEvent && currentData) {
        // Empty line = end of event
        try {
          const data = JSON.parse(currentData);
          parsed.push({ type: currentEvent, data });
        } catch (e) {
          // If data is plain text
          parsed.push({ type: currentEvent, data: { text: currentData } });
        }
        currentEvent = null;
        currentData = '';
        lastCompleteIndex = i;
      } else if (line === '' && !currentEvent) {
        lastCompleteIndex = i;
      }
    }

    // Keep incomplete event data in the buffer
    const remaining = lastCompleteIndex >= 0
      ? lines.slice(lastCompleteIndex + 1).join('\n')
      : buffer;

    return { parsed, remaining };
  }

  // ---------- Thinking Indicator ----------
  function showThinking(data, existingEl) {
    const thinkingText = data?.text || data?.content || '';

    if (existingEl) {
      // Update existing thinking indicator
      const textEl = existingEl.querySelector('.thinking-text');
      if (textEl && thinkingText) {
        textEl.textContent = thinkingText;
        textEl.style.display = 'block';
      }
      return existingEl;
    }

    const el = document.createElement('div');
    el.className = 'thinking-indicator';
    el.innerHTML = `
      <div class="message-avatar" style="background: var(--gradient-primary); box-shadow: 0 0 12px var(--primary-glow);">🤖</div>
      <div class="thinking-content">
        <div class="thinking-bubble">
          <div class="thinking-dots">
            <span></span><span></span><span></span>
          </div>
          <div class="thinking-text" style="display: ${thinkingText ? 'block' : 'none'}">${escapeHtml(thinkingText)}</div>
        </div>
      </div>
    `;
    messagesEl.appendChild(el);
    return el;
  }

  function removeThinking(el) {
    if (el && el.parentNode) {
      el.style.opacity = '0';
      el.style.transition = 'opacity 0.2s ease';
      setTimeout(() => el.remove(), 200);
    }
  }

  // ---------- Skill Call Card ----------
  function appendSkillCall(data) {
    const name = data.skill_name || data.name || '未知技能';
    const params = data.parameters || data.params || data.args || {};

    const el = document.createElement('div');
    el.className = 'skill-call-card';
    el.innerHTML = `
      <div class="skill-call-inner">
        <div class="skill-call-header">
          <div class="skill-call-icon">🔧</div>
          <div>
            <div class="skill-call-label">技能呼叫</div>
            <div class="skill-call-name">${escapeHtml(name)}</div>
          </div>
        </div>
        <div class="skill-call-body">
          <pre class="skill-call-params">${escapeHtml(JSON.stringify(params, null, 2))}</pre>
        </div>
      </div>
    `;
    messagesEl.appendChild(el);
  }

  // ---------- Skill Result Card ----------
  function appendSkillResult(data) {
    const success = data.success !== false;
    const statusClass = success ? 'success' : 'failure';
    const statusIcon = success ? '✓' : '✗';
    const statusLabel = success ? '執行成功' : '執行失敗';
    const resultData = data.result || data.data || data.output || data;

    const el = document.createElement('div');
    el.className = 'skill-result-card';
    el.innerHTML = `
      <div class="skill-result-inner ${statusClass}">
        <div class="skill-result-header ${statusClass}">
          <div class="result-status-icon ${statusClass}">${statusIcon}</div>
          <span class="result-status-text ${statusClass}">${statusLabel}</span>
        </div>
        <div class="skill-result-body">
          <pre class="skill-result-data">${escapeHtml(
            typeof resultData === 'string' ? resultData : JSON.stringify(resultData, null, 2)
          )}</pre>
        </div>
      </div>
    `;
    messagesEl.appendChild(el);
  }

  // ---------- Agent Response Message ----------
  function appendAgentMessage(text) {
    const time = formatTime();
    const el = document.createElement('div');
    el.className = 'message agent';
    const bubble = document.createElement('div');
    bubble.className = 'message-bubble';
    bubble.innerHTML = renderMarkdown(text);

    el.innerHTML = `
      <div class="message-avatar">🤖</div>
      <div class="message-content"></div>
    `;
    const content = el.querySelector('.message-content');
    content.appendChild(bubble);

    const timeEl = document.createElement('div');
    timeEl.className = 'message-time';
    timeEl.textContent = time;
    content.appendChild(timeEl);

    messagesEl.appendChild(el);
    return { el, bubble };
  }

  // ---------- Error Message ----------
  function appendError(msg) {
    const el = document.createElement('div');
    el.className = 'error-message';
    el.innerHTML = `
      <span class="error-message-icon">⚠️</span>
      <span>${escapeHtml(msg)}</span>
    `;
    messagesEl.appendChild(el);
  }

  // ---------- Utilities ----------
  function escapeHtml(str) {
    if (!str) return '';
    const map = { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#x27;' };
    return String(str).replace(/[&<>"']/g, (c) => map[c]);
  }

  function renderMarkdown(text) {
    if (!text) return '';
    // Simple markdown: bold, italic, code, line breaks
    let html = escapeHtml(text);
    html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');
    html = html.replace(/`(.+?)`/g, '<code style="background:hsla(0,0%,100%,0.08);padding:2px 6px;border-radius:4px;font-size:0.85em;">$1</code>');
    html = html.replace(/\n/g, '<br />');
    return html;
  }

  function formatTime() {
    const now = new Date();
    return now.toLocaleTimeString('zh-Hant', { hour: '2-digit', minute: '2-digit' });
  }

  function scrollToBottom() {
    requestAnimationFrame(() => {
      chatContainer.scrollTop = chatContainer.scrollHeight;
    });
  }

  // ---------- Boot ----------
  document.addEventListener('DOMContentLoaded', init);
})();
