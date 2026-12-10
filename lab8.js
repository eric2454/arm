/* Project quality controls use the same authenticated API and inventory data. */
(function () {
'use strict';
var model = {data:null,api:[],busy:false,error:'',user:''};
var text = {
  ru:{title:'Контроль системы',eyebrow:'LICENSE / HUB · КАЧЕСТВО ПРОЕКТА',intro:'Проверки связаны с лицензиями и установками, с которыми вы работаете в этой системе.',server:'Сервер и SQLite',local:'Данные этого браузера',licenses:'Видов ПО',installs:'Записей установок',catalog:'К лицензиям',rooms:'К установкам',refresh:'Обновить данные',run:'Проверить систему',running:'Выполняется проверка…',current:'Текущие данные проекта',checks:'Целостность и доступ',checked:'Проверено',loading:'Получаем состояние вашей базы…',passed:'Пройдено',failed:'Требует внимания',notRun:'Проверка ещё не запускалась',offline:'Сейчас открыт локальный файл: проверяются данные этого браузера. HTTP API и SQLite доступны при запуске проекта через сервер.',api:'Проверка API этого проекта',apiNote:'Запросы читают текущие записи и проверяют ограничения доступа. Лицензии и установки остаются без изменений.',endpoint:'Запрос',expected:'Ожидается',actual:'Получено',time:'Время, мс',result:'Результат',response:'Ответ',records:'записей',saved:'Последний сохранённый автоматический прогон',tests:'Автотесты пройдены',coverage:'Покрытие Python',bandit:'Замечания Bandit',loadRuns:'Сценарии нагрузки',savedNote:'Эти результаты относятся к сохранённому прогону; проверки текущей базы показаны выше.',noSaved:'Сохранённых результатов пока нет.',load:'Нагрузка на API лицензий',users:'Пользователи',requests:'Запросы',errors:'Ошибки',mean:'Среднее, мс',p95:'p95, мс',rps:'Запросов/с',cpu:'CPU, %',ram:'RAM пик, МиБ',loadNote:'Измерения сохранённого Locust-прогона. CPU и RAM относятся к процессу этого серверного приложения.',audit:'Журнал изменений проекта',auditNote:'Действия из общей базы: добавление, изменение и удаление лицензий и установок.',when:'Когда',who:'Пользователь',action:'Действие',resource:'Объект',noAudit:'Изменений пока нет. Добавьте или измените лицензию — действие появится здесь.',report:'Отчёт внутри проекта',reportNote:'Архитектура, тесты и графики доступны на этой же странице.',reportOpen:'Показать полный отчёт',reportClose:'Скрыть отчёт',reportTitle:'Отчёт о тестировании проекта',homeTitle:'Состояние учёта лицензий',homeText:'Контроль целостности, API и журнал изменений используют текущие записи проекта.',homeOpen:'Открыть контроль системы',connect:'Не удалось получить состояние сервера.',noLoad:'Сохранённых измерений нагрузки пока нет.',browser:'Браузер',valid:'Корректно',invalid:'Обнаружены некорректные записи',license_data:'Данные лицензий',installation_data:'Связи установок с лицензиями',settings:'Настройки учёта',session_role:'Текущий доступ',sqlite_integrity:'Целостность SQLite',foreign_keys:'Внешние ключи',create:'Добавлено',update:'Изменено',delete:'Удалено',license:'Лицензия',installation:'Установка',settingsResource:'Настройки',viewer:'Просмотр',admin:'Администратор'},
  kk:{title:'Жүйені бақылау',eyebrow:'LICENSE / HUB · ЖОБА САПАСЫ',intro:'Тексерулер осы жүйеде қолданып отырған лицензиялар мен орнатуларға байланыстырылған.',server:'Сервер және SQLite',local:'Осы браузердің деректері',licenses:'БҚ түрлері',installs:'Орнату жазбалары',catalog:'Лицензияларға өту',rooms:'Орнатуларға өту',refresh:'Деректерді жаңарту',run:'Жүйені тексеру',running:'Тексеру орындалуда…',current:'Жобаның ағымдағы деректері',checks:'Тұтастық пен қолжетімділік',checked:'Тексерілген уақыт',loading:'Деректер қорының күйі алынуда…',passed:'Өтті',failed:'Назар аудару қажет',notRun:'Тексеру әлі іске қосылмады',offline:'Жергілікті файл ашылған: осы браузердің деректері тексеріледі. HTTP API мен SQLite жобаны сервер арқылы іске қосқанда қолжетімді.',api:'Осы жобаның API тексеруі',apiNote:'Сұраныстар ағымдағы жазбалар мен қолжетімділік шектеулерін тексереді. Лицензиялар мен орнатулар өзгермейді.',endpoint:'Сұраныс',expected:'Күтілетін нәтиже',actual:'Алынған нәтиже',time:'Уақыт, мс',result:'Нәтиже',response:'Жауап',records:'жазба',saved:'Соңғы сақталған автоматты тексеру',tests:'Өткен автоматты тесттер',coverage:'Python кодының қамтылуы',bandit:'Bandit ескертулері',loadRuns:'Жүктеме сценарийлері',savedNote:'Бұл нәтижелер сақталған тексеруге жатады; ағымдағы қордың тексерулері жоғарыда көрсетілген.',noSaved:'Сақталған нәтижелер әзірге жоқ.',load:'Лицензиялар API жүктемесі',users:'Пайдаланушылар',requests:'Сұраныстар',errors:'Қателер',mean:'Орташа, мс',p95:'p95, мс',rps:'Сұраныс/с',cpu:'CPU, %',ram:'RAM шыңы, МиБ',loadNote:'Сақталған Locust тексеруінің өлшемдері. CPU мен RAM осы серверлік қолданба процесіне тиесілі.',audit:'Жоба өзгерістерінің журналы',auditNote:'Ортақ қордағы лицензиялар мен орнатуларды қосу, өзгерту және жою әрекеттері.',when:'Уақыт',who:'Пайдаланушы',action:'Әрекет',resource:'Нысан',noAudit:'Әзірге өзгеріс жоқ. Лицензияны қосыңыз немесе өзгертіңіз — әрекет осында көрсетіледі.',report:'Жоба ішіндегі есеп',reportNote:'Архитектура, тесттер мен графиктер осы бетте қолжетімді.',reportOpen:'Толық есепті көрсету',reportClose:'Есепті жасыру',reportTitle:'Жобаны тестілеу есебі',homeTitle:'Лицензияларды есепке алу күйі',homeText:'Тұтастық, API тексеруі және өзгерістер журналы жобаның ағымдағы жазбаларын қолданады.',homeOpen:'Жүйені бақылауды ашу',connect:'Сервер күйін алу мүмкін болмады.',noLoad:'Жүктеме өлшемдері әзірге сақталмаған.',browser:'Браузер',valid:'Дұрыс',invalid:'Қате жазбалар анықталды',license_data:'Лицензиялар деректері',installation_data:'Орнатулардың лицензиялармен байланысы',settings:'Есеп параметрлері',session_role:'Ағымдағы қолжетімділік',sqlite_integrity:'SQLite тұтастығы',foreign_keys:'Сыртқы кілттер',create:'Қосылды',update:'Өзгертілді',delete:'Жойылды',license:'Лицензия',installation:'Орнату',settingsResource:'Параметрлер',viewer:'Қарау',admin:'Әкімші'},
  en:{title:'System checks',eyebrow:'LICENSE / HUB · PROJECT QUALITY',intro:'These checks use the same licenses and installations that you manage in this application.',server:'Server and SQLite',local:'This browser’s data',licenses:'Software products',installs:'Installation records',catalog:'Open licenses',rooms:'Open installations',refresh:'Refresh data',run:'Check system',running:'Checking…',current:'Current project data',checks:'Integrity and access',checked:'Checked',loading:'Loading your database status…',passed:'Passed',failed:'Needs attention',notRun:'Checks have not been run yet',offline:'A local file is open: checks use this browser’s data. HTTP API and SQLite are available when you launch the project server.',api:'Check this project’s API',apiNote:'Requests read current records and verify access restrictions. Licenses and installations remain unchanged.',endpoint:'Request',expected:'Expected',actual:'Actual',time:'Time, ms',result:'Result',response:'Response',records:'records',saved:'Last saved automated run',tests:'Automated tests passed',coverage:'Python coverage',bandit:'Bandit findings',loadRuns:'Load scenarios',savedNote:'These results belong to a saved run; current database checks are displayed above.',noSaved:'No saved results yet.',load:'License API load',users:'Users',requests:'Requests',errors:'Errors',mean:'Mean, ms',p95:'p95, ms',rps:'Requests/s',cpu:'CPU, %',ram:'Peak RAM, MiB',loadNote:'Measurements from a saved Locust run. CPU and RAM belong to this server application process.',audit:'Project change history',auditNote:'Changes in the shared database: creating, editing and deleting licenses and installations.',when:'When',who:'User',action:'Action',resource:'Resource',noAudit:'No changes yet. Add or edit a license to see the action here.',report:'Report inside the project',reportNote:'Architecture, tests and charts are available on this page.',reportOpen:'Show full report',reportClose:'Hide report',reportTitle:'Project testing report',homeTitle:'License inventory status',homeText:'Integrity checks, API probes and change history use current project records.',homeOpen:'Open system checks',connect:'Could not load the server status.',noLoad:'No saved load measurements yet.',browser:'Browser',valid:'Valid',invalid:'Invalid records found',license_data:'License records',installation_data:'Installation-to-license links',settings:'Inventory settings',session_role:'Current access',sqlite_integrity:'SQLite integrity',foreign_keys:'Foreign keys',create:'Created',update:'Updated',delete:'Deleted',license:'License',installation:'Installation',settingsResource:'Settings',viewer:'Read access',admin:'Administrator'}
};
function language(){return /^(kk|en)$/.test(document.documentElement.lang)?document.documentElement.lang:'ru';}
function t(key){return text[language()][key] || key;}
function e(value){return esc(value === undefined || value === null ? '—' : value);}
function current(){return window.db || {users:[],licenses:[],installs:[],warnDays:60,budgetMonths:12};}
function login(){var state=current();return state.users[0] ? state.users[0].login : '';}
function online(){return location.protocol !== 'file:';}
function num(value,digits){return typeof value==='number' && Number.isFinite(value) ? value.toLocaleString(language()==='en'?'en-US':'ru-RU',{maximumFractionDigits:digits===undefined?1:digits}) : '—';}
function stamp(value){var date=new Date(value);return Number.isNaN(date.getTime())?'—':date.toLocaleString(language()==='en'?'en-GB':'ru-RU',{timeZone:'Asia/Oral'});}
function tag(status){return '<span class="tag '+(status==='passed'?'ok':'bad')+'">'+e(t(status==='passed'?'passed':'failed'))+'</span>';}
function cardNumber(value,label,testid){return '<div class="kpi"><b'+(testid?' data-testid="'+testid+'"':'')+'>'+e(value)+'</b><span>'+e(label)+'</span></div>';}
function localChecks(){
  var state=current(),ids=state.licenses.map(function(item){return item.id;});
  var licenses=state.licenses.every(function(item){return !!item.name && Number.isSafeInteger(item.total) && item.total>0 && Number.isFinite(item.price) && item.price>=0;});
  var installs=state.installs.every(function(item){return ids.indexOf(item.lic)>=0 && !!item.room && Number.isSafeInteger(item.count) && item.count>0;});
  var settings=Number.isInteger(state.warnDays)&&state.warnDays>=1&&state.warnDays<=3650&&Number.isInteger(state.budgetMonths)&&state.budgetMonths>=1&&state.budgetMonths<=60;
  return [{id:'license_data',status:licenses?'passed':'failed',detail:state.licenses.length+' '+t('records')},{id:'installation_data',status:installs?'passed':'failed',detail:state.installs.length+' '+t('records')},{id:'settings',status:settings?'passed':'failed',detail:t(settings?'valid':'invalid')}];
}
function checksHtml(data){
  var checks=data ? data.checks : online()?[]:localChecks();
  if(!checks.length)return '<p class="lab-note">'+e(t('loading'))+'</p>';
  return '<div class="quality-checklist">'+checks.map(function(check){return '<div class="quality-check" data-check="'+e(check.id)+'"><span class="quality-check-icon '+(check.status==='passed'?'ok':'bad')+'" aria-hidden="true">'+(check.status==='passed'?'✓':'!')+'</span><div><b>'+e(t(check.id)===check.id?check.label:t(check.id))+'</b><small>'+e(check.detail)+'</small></div>'+tag(check.status)+'</div>';}).join('')+'</div>';
}
function apiHtml(){
  if(!model.api.length)return '';
  return '<div class="wrap"><table><thead><tr><th>'+e(t('endpoint'))+'</th><th>'+e(t('expected'))+'</th><th>'+e(t('actual'))+'</th><th>'+e(t('time'))+'</th><th>'+e(t('result'))+'</th></tr></thead><tbody>'+model.api.map(function(row){return '<tr data-testid="quality-api-row" data-status="'+row.status+'" data-expected="'+row.expected+'" data-actual="'+e(row.actual)+'"><td><code>GET '+e(row.path)+'</code>'+(row.anonymous?' <small>('+e(t('viewer'))+' / anonymous)</small>':'')+'<details><summary>'+e(t('response'))+'</summary><pre>'+e(JSON.stringify(row.response,null,2))+'</pre></details></td><td>'+row.expected+'</td><td>'+e(row.actual)+'</td><td>'+num(row.ms)+'</td><td>'+tag(row.status)+'</td></tr>';}).join('')+'</tbody></table></div>';
}
function savedHtml(data){
  var saved=data && data.saved, fallback=window.LAB8_RESULTS;
  if(!saved && fallback)saved={tests:fallback.tests,security:fallback.security,load:fallback.load};
  if(!saved)return '<p class="lab-note">'+e(t('noSaved'))+'</p>';
  var tests=saved.tests || {}, security=saved.security || {}, load=saved.load || {};
  return '<div class="cards quality-saved-metrics">'+cardNumber(tests.total?tests.passed+' / '+tests.total:'—',t('tests'))+cardNumber(typeof tests.coveragePercent==='number'?num(tests.coveragePercent)+'%':'—',t('coverage'))+cardNumber(security.findings===undefined?'—':security.findings,t('bandit'))+cardNumber(load.completedCount===undefined?'—':load.completedCount+' / 4',t('loadRuns'))+'</div><p class="lab-note">'+e(t('savedNote'))+(fallback && fallback.generatedAt?' '+e(stamp(fallback.generatedAt))+'.':'')+'</p>';
}
function loadHtml(data){
  var load=data && data.saved && data.saved.load, runs=load && load.runs;
  if(!runs || !runs.length)return '<p class="lab-note">'+e(t('noLoad'))+'</p>';
  var max=Math.max.apply(null,runs.map(function(run){return Number(run.meanMs)||0;}))||1;
  var chart='<div class="quality-load-chart" aria-label="'+e(t('mean'))+'">'+runs.map(function(run){var width=Math.max(1,Math.min(100,(Number(run.meanMs)||0)/max*100));return '<div><span>'+e(run.users)+'</span><i style="--quality-bar:'+width+'%"><b></b></i><strong>'+num(run.meanMs,2)+' ms</strong></div>';}).join('')+'</div>';
  var headers=['users','requests','errors','mean','p95','rps','cpu','ram'];
  return chart+'<div class="wrap"><table><thead><tr>'+headers.map(function(key){return '<th>'+e(t(key))+'</th>';}).join('')+'</tr></thead><tbody>'+runs.map(function(run){return '<tr data-testid="quality-load-row"><td>'+e(run.users)+'</td><td>'+num(run.requests,0)+'</td><td>'+num(run.failures,0)+'</td><td>'+num(run.meanMs,2)+'</td><td>'+num(run.p95Ms,2)+'</td><td>'+num(run.rps,2)+'</td><td>'+num(run.cpuMean,2)+'</td><td>'+num(run.ramPeak,2)+'</td></tr>';}).join('')+'</tbody></table></div><p class="lab-note">'+e(t('loadNote'))+'</p>';
}
function auditHtml(data){
  if(!data || !data.audit || !data.audit.length)return '<p class="lab-note">'+e(t('noAudit'))+'</p>';
  return '<div class="wrap"><table><thead><tr>'+['when','who','action','resource'].map(function(key){return '<th>'+e(t(key))+'</th>';}).join('')+'</tr></thead><tbody>'+data.audit.map(function(row){var resource=row.resource==='settings'?t('settingsResource'):t(row.resource);return '<tr data-testid="quality-audit-row" data-action="'+e(row.action)+'" data-resource="'+e(row.resource)+'"><td>'+e(stamp(row.created_at))+'</td><td>'+e(row.login)+'</td><td>'+e(t(row.action))+'</td><td>'+e(resource)+(row.resource_id?' #'+e(row.resource_id):'')+'</td></tr>';}).join('')+'</tbody></table></div>';
}
function contentHtml(){
  var data=model.data, state=current(), counts=data?data.counts:{licenses:state.licenses.length,installs:state.installs.length};
  var role=document.documentElement.dataset.role;
  return '<div class="cards quality-current-cards">'+cardNumber(counts.licenses,t('licenses'),'quality-current-license-count')+cardNumber(counts.installs,t('installs'),'quality-current-install-count')+'<div class="kpi"><b class="quality-source">'+e(online()?t('server'):t('browser'))+'</b><span>'+e(t('current'))+'</span></div></div>'+
    (!online()?'<div class="alert warn">'+e(t('offline'))+'</div>':'')+(model.error?'<div class="alert bad" role="alert">'+e(model.error)+'</div>':'')+
    '<section class="card"><div class="quality-section-heading"><div><h3>'+e(t('checks'))+'</h3>'+(data?'<p class="lab-note">'+e(t('checked'))+': '+e(stamp(data.checkedAt))+'</p>':'')+'</div><button class="btn small" onclick="refreshProjectQuality()"'+(model.busy?' disabled':'')+'>'+e(t('refresh'))+'</button></div>'+checksHtml(data)+'</section>'+
    '<section class="card"><div class="quality-section-heading"><div><h3>'+e(t('api'))+'</h3><p class="lab-note">'+e(t('apiNote'))+'</p></div><button class="btn" data-testid="quality-run-checks" onclick="runProjectChecks()"'+(model.busy||!online()?' disabled':'')+'>'+e(t(model.busy?'running':'run'))+'</button></div><p class="lab-note" data-testid="quality-check-status" data-running="'+String(model.busy)+'" aria-live="polite">'+e(t(model.busy?'running':model.api.length?'checked':'notRun'))+'</p>'+apiHtml()+'</section>'+
    '<section class="card"><h3>'+e(t('saved'))+'</h3>'+savedHtml(data)+'</section>'+
    '<section class="card"><h3>'+e(t('load'))+'</h3>'+loadHtml(data)+'</section>'+
    (online()&&role==='admin'?'<section class="card"><h3>'+e(t('audit'))+'</h3><p class="lab-note">'+e(t('auditNote'))+'</p>'+auditHtml(data)+'</section>':'')+
    '<section class="card quality-report"><div class="quality-section-heading"><div><h3>'+e(t('report'))+'</h3><p class="lab-note">'+e(t('reportNote'))+'</p></div><button class="btn small" data-testid="quality-report-toggle" onclick="toggleProjectReport()" aria-expanded="false">'+e(t('reportOpen'))+'</button></div><div id="qualityReportHost"></div></section>';
}
function paint(){var host=document.getElementById('projectQualityContent');if(host)host.innerHTML=contentHtml();}
window.pageLab8=function(){return '<section class="lab-hero"><div><span class="lab-eyebrow">'+e(t('eyebrow'))+'</span><h1>'+e(t('title'))+'</h1><p>'+e(t('intro'))+'</p><div class="quality-hero-actions"><button class="btn" onclick="go(2)">'+e(t('catalog'))+'</button><button class="btn" onclick="go(3)">'+e(t('rooms'))+'</button></div></div><span class="lab-badge">'+e(online()?t('server'):t('local'))+'</span></section><div id="projectQualityContent">'+contentHtml()+'</div>';};
window.projectQualitySummary=function(){var state=current();return '<section class="card quality-home-widget" data-testid="home-quality-widget"><div><span class="lab-eyebrow">'+e(t('current'))+'</span><h3>'+e(t('homeTitle'))+'</h3><p>'+e(t('homeText'))+'</p><div class="quality-home-counts"><span><b>'+state.licenses.length+'</b> '+e(t('licenses'))+'</span><span><b>'+state.installs.length+'</b> '+e(t('installs'))+'</span></div></div><button class="btn" onclick="go(6)">'+e(t('homeOpen'))+'</button></section>';};
window.refreshProjectQuality=async function(){
  var user=login();
  if(!online()){model.data=null;paint();return;}
  try{var data=await window.projectRequest('/quality');if(user!==login())return;model.data=data;model.error='';paint();}
  catch(error){if(user!==login())return;model.error=error.message||t('connect');paint();}
};
window.mountProjectQuality=function(){
  if(model.user!==login()){model={data:null,api:[],busy:false,error:'',user:login()};}
  if(online())window.refreshProjectQuality();else paint();
};
async function probe(path,authenticated){
  if(window.projectProbe)return window.projectProbe(path,authenticated);
  var started=performance.now();
  if(!authenticated){var response=await fetch('/api'+path,{credentials:'omit',cache:'no-store'});return {status:response.status,body:await response.json(),durationMs:performance.now()-started};}
  try{return {status:200,body:await window.projectRequest(path),durationMs:performance.now()-started};}
  catch(error){return {status:error.status||0,body:error.response||{error:error.message},durationMs:performance.now()-started};}
}
window.runProjectChecks=async function(){
  if(model.busy||!online())return;
  var user=login();model.busy=true;model.api=[];model.error='';paint();
  var cases=[['/health',200,true],['/state',200,true],['/licenses',200,true],['/installations',200,true],['/licenses/9007199254740991',404,true],['/state',401,false]];
  try{
    await window.refreshProjectQuality();
    for(var index=0;index<cases.length;index++){
      var item=cases[index],result;
      try{result=await probe(item[0],item[2]);}catch(error){result={status:0,body:{error:error.message},durationMs:0};}
      if(user!==login())return;
      model.api.push({path:'/api'+item[0],expected:item[1],actual:result.status,ms:result.durationMs,response:result.body,status:result.status===item[1]?'passed':'failed',anonymous:!item[2]});
      paint();
    }
  }finally{model.busy=false;if(user===login())paint();}
};
window.toggleProjectReport=function(){var host=document.getElementById('qualityReportHost'),button=document.querySelector('[data-testid="quality-report-toggle"]');if(!host||!button)return;var opened=!!host.firstChild;host.innerHTML=opened?'':'<iframe data-testid="quality-report-frame" src="lab8-report.html" title="'+e(t('reportTitle'))+'" loading="lazy"></iframe>';button.setAttribute('aria-expanded',String(!opened));button.textContent=t(opened?'reportOpen':'reportClose');};
var previous=language();
new MutationObserver(function(){var next=language();if(previous===next)return;previous=next;if(document.getElementById('projectQualityContent')){var content=document.getElementById('content');content.innerHTML=window.pageLab8();}else{var widget=document.querySelector('[data-testid="home-quality-widget"]');if(widget)widget.outerHTML=window.projectQualitySummary();}}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
})();

