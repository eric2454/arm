/* Server adapter. The original file:// demonstration keeps its local data. */
(function () {
'use strict';
if (location.protocol === 'file:') {
  if (!byId('app').classList.contains('hide')) render();
  return;
}
var token = '';
try { token = sessionStorage.getItem('lic_api_token') || ''; } catch (e) {}
var busy = false;
var authHint = document.querySelector('#auth .hint');
authHint.textContent = 'Серверный режим · логин admin · пароль задан при первом запуске сервера. Регистрация даёт доступ для просмотра.';
byId('fPass').placeholder = 'Пароль (от 10 символов: A–Z, a–z, 0–9)';
byId('fLogin').autocomplete = 'username';
byId('fPass').autocomplete = 'current-password';
byId('fPass2').autocomplete = 'new-password';
byId('authErr').setAttribute('role', 'alert');
var notice = document.createElement('div');
notice.id = 'serverNotice';
notice.setAttribute('role', 'status');
notice.setAttribute('aria-live', 'polite');
document.body.appendChild(notice);
var noticeTimer;
function message(text) {
  notice.textContent = text;
  notice.classList.add('visible');
  clearTimeout(noticeTimer);
  noticeTimer = setTimeout(function () { notice.classList.remove('visible'); }, 6500);
}
function remember(value) {
  token = value;
  try { if (value) sessionStorage.setItem('lic_api_token', value); else sessionStorage.removeItem('lic_api_token'); } catch (e) {}
}
function signOut() {
  remember('');
  document.documentElement.removeAttribute('data-role');
  db = {users: [], licenses: [], installs: [], warnDays: 60, budgetMonths: 12};
  me = ''; q = ''; editingLicense = null;
  byId('app').classList.add('hide');
  byId('auth').classList.remove('hide');
  byId('content').textContent = '';
  byId('fPass').value = ''; byId('fPass2').value = '';
}
async function api(path, method, data) {
  var headers = {Accept: 'application/json'};
  if (token) headers.Authorization = 'Bearer ' + token;
  if (data !== undefined) headers['Content-Type'] = 'application/json';
  var response;
  try {
    response = await fetch('/api' + path, {method: method || 'GET', headers: headers, body: data === undefined ? undefined : JSON.stringify(data), cache: 'no-store'});
  } catch (e) { throw new Error('Нет связи с сервером. Проверьте, что python app.py запущен.'); }
  var body = response.status === 204 ? {} : await response.json().catch(function () { return {}; });
  if (!response.ok) {
    if (response.status === 401 && token) { signOut(); byId('authErr').textContent = 'Сессия истекла. Войдите снова.'; }
    var errors = {
      'Invalid login or password': 'Неверный логин или пароль',
      'Authentication required': 'Войдите в систему',
      'Administrator access required': 'Изменять данные может только администратор',
      'Login is already registered': 'Такой логин уже занят',
      'Password is required': 'Введите пароль',
      'Password must contain 10 to 128 characters, uppercase, lowercase and a digit': 'Пароль: 10–128 символов, заглавная и строчная буква, цифра'
    };
    var error = new Error(errors[body.error] || body.error || 'Ошибка запроса: ' + response.status);
    error.status = response.status;
    error.response = body;
    throw error;
  }
  return body;
}
window.projectRequest = api;
window.projectProbe = async function (path, authenticated) {
  if (!/^\/[A-Za-z0-9_\/-]+$/.test(path)) throw new Error('Invalid API path');
  var headers = {Accept: 'application/json'};
  if (authenticated !== false && token) headers.Authorization = 'Bearer ' + token;
  var started = performance.now();
  var response = await fetch('/api' + path, {method: 'GET', headers: headers, cache: 'no-store', credentials: 'omit'});
  var body = await response.json().catch(function () { return null; });
  return {status: response.status, body: body, durationMs: Math.round((performance.now() - started) * 10) / 10};
};
async function refresh() {
  var state = await api('/state');
  db = {users: [state.user], licenses: state.licenses, installs: state.installs, warnDays: state.warnDays, budgetMonths: state.budgetMonths};
  document.documentElement.dataset.role = state.user.role;
  return state.user;
}
async function mutate(path, method, data) {
  if (busy) return;
  busy = true;
  try {
    await api(path, method, data);
    await refresh();
    editingLicense = null;
    render();
    message('Изменения сохранены на сервере');
  } catch (e) { message(e.message); }
  finally { busy = false; }
}
window.submitAuth = async function () {
  if (busy) return;
  var err = byId('authErr');
  var payload = {login: byId('fLogin').value.trim(), password: byId('fPass').value};
  if (authMode === 'reg') {
    payload.name = byId('fName').value.trim();
    if (payload.password !== byId('fPass2').value) { err.textContent = 'Пароли не совпадают'; return; }
    if (!/^(?=.*[a-z])(?=.*[A-Z])(?=.*\d).{10,128}$/.test(payload.password)) {
      err.textContent = 'Пароль: 10–128 символов, заглавная и строчная латинская буква, цифра'; return;
    }
  }
  busy = true; byId('authBtn').disabled = true; err.textContent = '';
  try {
    var result = await api('/auth/' + (authMode === 'reg' ? 'register' : 'login'), 'POST', payload);
    remember(result.token);
    var user = await refresh();
    byId('fPass').value = ''; byId('fPass2').value = '';
    showApp(user.login);
  } catch (e) { err.textContent = e.message; }
  finally { busy = false; byId('authBtn').disabled = false; }
};
window.logout = async function () {
  if (busy) return;
  busy = true;
  try { await api('/auth/logout', 'POST'); signOut(); }
  catch (e) { message(e.message); }
  finally { busy = false; }
};
window.addLicense = function () {
  var priceText = byId('lPrice').value.trim();
  if (!priceText) { message('Заполните название, количество и цену'); return; }
  var data = {name: byId('lName').value.trim(), type: byId('lType').value, total: Number(byId('lTotal').value), price: Number(priceText), expires: byId('lType').value === 'Подписка' ? byId('lExp').value : ''};
  if (!Number.isFinite(data.price) || !Number.isSafeInteger(data.total)) { message('Проверьте количество и цену'); return; }
  return mutate('/licenses' + (editingLicense === null ? '' : '/' + editingLicense), editingLicense === null ? 'POST' : 'PUT', data);
};
window.delLicense = function (id) { if (confirm('Удалить лицензию и её установки?')) return mutate('/licenses/' + id, 'DELETE'); };
window.addInstall = function () {
  return mutate('/installations', 'POST', {lic: Number(byId('iLic').value), room: byId('iRoom').value.trim(), count: Number(byId('iCount').value)});
};
window.delInstall = function (id) { return mutate('/installations/' + id, 'DELETE'); };
var settingsQueue = Promise.resolve();
var settingsVersion = 0;
window.save = function () {
  var settings = {warnDays: db.warnDays, budgetMonths: db.budgetMonths};
  var version = ++settingsVersion;
  message('Сохранение настроек…');
  settingsQueue = settingsQueue.then(async function () {
    var saved = false;
    try { await api('/settings', 'PUT', settings); saved = true; }
    catch (e) { message(e.message); }
    if (version === settingsVersion && token) {
      try { await refresh(); if (!byId('app').classList.contains('hide')) render(); if (saved) message('Настройки сохранены'); } catch (e) { message(e.message); }
    }
  });
  return settingsQueue;
};
if (token) refresh().then(function (user) { showApp(user.login); }).catch(function (e) { signOut(); byId('authErr').textContent = e.message; });
})();
