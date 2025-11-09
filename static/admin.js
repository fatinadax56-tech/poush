async function fetchSubscribers(){
  const token = localStorage.getItem('admin_token');
  if (!token){
    document.getElementById('subscribersList').innerText = 'No admin token set.';
    return;
  }
  const res = await fetch('/api/v1/list_subscribers', { headers: { 'X-Admin-Token': token } });
  if (res.status === 401){
    document.getElementById('subscribersList').innerText = 'Unauthorized. Check token.';
    return;
  }
  const data = await res.json();
  const container = document.getElementById('subscribersList');
  if (!Array.isArray(data) || data.length === 0) {
    container.innerHTML = '<div>No subscribers</div>';
    return;
  }
  const rows = data.map(s => `<div class="card mb-2"><div class="card-body"><strong>ID:</strong> ${s.id} - <strong>Active:</strong> ${s.is_active} - <strong>Created:</strong> ${s.created_at} - <strong>Last OK:</strong> ${s.last_ok_at || '-'}<br><small>${s.user_agent || ''}</small></div></div>`).join('');
  container.innerHTML = rows;
}

document.getElementById('saveToken').addEventListener('click', ()=>{
  const v = document.getElementById('adminToken').value.trim();
  if (v) { localStorage.setItem('admin_token', v); fetchSubscribers(); }
});

// Send form
document.getElementById('sendForm').addEventListener('submit', async (e)=>{
  e.preventDefault();
  const token = localStorage.getItem('admin_token');
  if (!token) return alert('Set admin token first');
  const title = document.getElementById('title').value.trim();
  const body = document.getElementById('body').value.trim();
  const url = document.getElementById('url').value.trim();
  const tag = document.getElementById('tag').value.trim();

  const res = await fetch('/api/v1/send_all', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', 'X-Admin-Token': token },
    body: JSON.stringify({ title, body, url, tag, ttl: 3600 })
  });
  const data = await res.json();
  document.getElementById('sendResult').innerText = JSON.stringify(data);
  fetchSubscribers();
});

// on load, populate token field from localStorage and fetch subscribers
window.addEventListener('load', ()=>{
  const token = localStorage.getItem('admin_token') || '';
  document.getElementById('adminToken').value = token;
  if (token) fetchSubscribers();
});
