/* =============================================================
   НАСТРОЙКИ ФУТЕРА — меняй этот блок под себя.
   Текст: { ru: 'Русский', kk: 'Қазақша', en: 'English' }
   Ссылка соцсети: замени url на адрес своего профиля.
   Чтобы добавить соцсеть, скопируй строку внутри socials.
   ============================================================= */
window.DEPARTMENT_FOOTER = {
  brand: 'LICENSE / HUB',
  name: {ru:'Цифровая кафедра', kk:'Цифрлық кафедра', en:'Digital department'},
  description: {
    ru:'Программное обеспечение под контролем. Больше времени для науки и обучения.',
    kk:'Бағдарламалық қамту бақылауда. Ғылым мен оқуға көбірек уақыт.',
    en:'Software under control. More time for research and learning.'
  },
  country: {ru:'Казахстан', kk:'Қазақстан', en:'Kazakhstan'},
  // Оставь пустым, чтобы скрыть контакт. Например: 'department@example.kz'.
  email: '',
  phone: '',
  socials: [
    {name:'Instagram', url:'https://www.instagram.com/', icon:'instagram'},
    {name:'Telegram', url:'https://telegram.org/', icon:'telegram'},
    {name:'WhatsApp', url:'https://www.whatsapp.com/', icon:'whatsapp'}
  ],
  // page — номер существующего раздела сайта; url — внешняя ссылка.
  columns: [
    {title:{ru:'Навигация',kk:'Навигация',en:'Explore'}, links:[
      {text:{ru:'Главная страница',kk:'Басты бет',en:'Home'},page:0},
      {text:{ru:'Каталог лицензий',kk:'Лицензиялар тізімі',en:'License catalog'},page:2},
      {text:{ru:'Установки в аудиториях',kk:'Аудиториялардағы орнатулар',en:'Classroom installations'},page:3},
      {text:{ru:'Планирование бюджета',kk:'Бюджетті жоспарлау',en:'Budget planning'},page:4}
    ]},
    {title:{ru:'Помощь',kk:'Көмек',en:'Support'}, links:[
      {text:{ru:'Сводка и предупреждения',kk:'Қорытынды мен ескертулер',en:'Summary and alerts'},page:1},
      {text:{ru:'Задать вопрос помощнику',kk:'Көмекшіге сұрақ қою',en:'Ask the assistant'},page:5},
      {text:{ru:'Контроль системы',kk:'Жүйені тексеру',en:'System checks'},page:6},
      {text:{ru:'О проекте',kk:'Жоба туралы',en:'About this project'},action:'about'}
    ]}
  ],
  about: {
    ru:'Система помогает кафедре учитывать лицензии программ, контролировать установки и сроки продления, планировать закупки. Данные хранятся в этом браузере.',
    kk:'Жүйе кафедраға бағдарлама лицензияларын есепке алуға, орнатулар мен ұзарту мерзімдерін бақылауға және сатып алуды жоспарлауға көмектеседі. Деректер осы браузерде сақталады.',
    en:'This system helps the department track software licenses, monitor installations and renewals, and plan purchases. Data is stored in this browser.'
  },
  copyright: {ru:'Учёт лицензий ПО · Кафедра',kk:'БҚ лицензияларын есепке алу · Кафедра',en:'Software license management · Department'}
};

/* Ниже — логика. Для изменения ссылок достаточно настроек выше. */
(function(){
'use strict';
var config=window.DEPARTMENT_FOOTER;
if(location.protocol!=='file:')config.about={ru:'Система учёта лицензий кафедры. Данные хранятся в SQLite на сервере; изменения доступны администратору. Лабораторная №8: интеграционные тесты, нагрузка, безопасность и CI.',kk:'Кафедра лицензияларын есепке алу жүйесі. Деректер сервердегі SQLite қорында сақталады; оларды әкімші өзгертеді. №8 зертхана: интеграция, жүктеме, қауіпсіздік және CI.',en:'Department license inventory. Data is stored in server-side SQLite; administrators can edit records. Lab 8 adds integration, load and security checks with CI.'};
var icons={
 instagram:'<rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.5" cy="6.5" r=".7" fill="currentColor" stroke="none"/>',
 telegram:'<path d="m21 3-4 18-6-5-4 3 1-6L21 3 3 10l5 3m3 3 6-8"/>',
 whatsapp:'<path d="M20 11.5a8 8 0 0 1-12 7L3 20l1.5-5A8 8 0 1 1 20 11.5Z"/><path d="M8 7c0 5 4 9 8 9l1-3-3-1-1 1-3-3 1-1-1-2Z"/>'
};
function escapeText(value){return String(value).replace(/[&<>"']/g,function(c){return {'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c];});}
function language(){return /^(kk|en)$/.test(document.documentElement.lang)?document.documentElement.lang:'ru';}
function text(value){return typeof value==='string'?value:value[language()]||value.ru||'';}
function safeUrl(value){try{var url=new URL(value);return /^https?:$/.test(url.protocol)?url.href:null;}catch(e){return null;}}
var footer=document.createElement('footer');footer.id='departmentFooter';footer.className='department-footer';document.body.appendChild(footer);
var dialog=document.createElement('dialog');dialog.className='footer-dialog';document.body.appendChild(dialog);
function renderFooter(){
 var l=language(),labels={ru:['На связи','Наши соцсети','Наверх','О проекте','Закрыть','Учёт. Порядок. Развитие.'],kk:['Байланыс','Әлеуметтік желілер','Жоғары','Жоба туралы','Жабу','Есеп. Тәртіп. Даму.'],en:['Get in touch','Follow us','Back to top','About this project','Close','Track. Organize. Grow.']}[l];
 var columns=config.columns.map(function(column){return '<nav class="df-column" aria-label="'+escapeText(text(column.title))+'"><h3>'+escapeText(text(column.title))+'</h3>'+column.links.map(function(link){
  var label=escapeText(text(link.text)),url=safeUrl(link.url);
  if(url)return '<a href="'+escapeText(url)+'" target="_blank" rel="noopener noreferrer">'+label+' ↗</a>';
  if(Number.isInteger(link.page)&&link.page>=0&&link.page<=6)return '<button type="button" data-page="'+link.page+'">'+label+'</button>';
  if(link.action==='about')return '<button type="button" data-about>'+label+'</button>';
  return '<span>'+label+'</span>';
 }).join('')+'</nav>';}).join('');
 var socials=config.socials.map(function(social){var url=safeUrl(social.url);if(!url)return '';return '<a class="df-social" href="'+escapeText(url)+'" target="_blank" rel="noopener noreferrer" aria-label="'+escapeText(social.name)+'"><svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'+(icons[social.icon]||icons.instagram)+'</svg><span>'+escapeText(social.name)+'</span><span class="df-arrow">↗</span></a>';}).join('');
 var contacts='';if(config.email)contacts+='<a href="mailto:'+encodeURIComponent(config.email)+'">'+escapeText(config.email)+'</a>';if(config.phone)contacts+='<a href="tel:'+escapeText(config.phone.replace(/[^+\d]/g,''))+'">'+escapeText(config.phone)+'</a>';
 footer.innerHTML='<div class="df-inner"><div class="df-topline"><span class="df-wordmark"><span class="df-mark" aria-hidden="true">L<span>H</span></span>'+escapeText(config.brand)+'</span><span class="df-motto">'+labels[5]+'</span></div><div class="df-grid"><div class="df-intro"><h2>'+escapeText(text(config.name))+'<span class="df-dot">.</span></h2><p>'+escapeText(text(config.description))+'</p><span class="df-country">🇰🇿 '+escapeText(text(config.country))+'</span></div>'+columns+'<div class="df-column df-contact"><h3>'+labels[0]+'</h3>'+contacts+'<span class="df-social-label">'+labels[1]+'</span><div class="df-socials">'+socials+'</div></div></div><div class="df-bottom"><small>© '+new Date().getFullYear()+' '+escapeText(text(config.copyright))+'</small><button type="button" data-top>'+labels[2]+' <span aria-hidden="true">↑</span></button></div></div>';
 dialog.innerHTML='<form method="dialog"><button class="df-close" aria-label="'+labels[4]+'">×</button></form><h2>'+labels[3]+'</h2><p>'+escapeText(text(config.about))+'</p>';
}
footer.addEventListener('click',function(event){var button=event.target.closest('button');if(!button)return;if(button.hasAttribute('data-page')){window.go(Number(button.dataset.page));document.getElementById('content').scrollIntoView({behavior:'smooth',block:'start'});}if(button.hasAttribute('data-about'))dialog.showModal();if(button.hasAttribute('data-top'))window.scrollTo({top:0,behavior:'smooth'});});
var previous=language();new MutationObserver(function(){var current=language();if(current!==previous){previous=current;renderFooter();}}).observe(document.documentElement,{attributes:true,attributeFilter:['lang']});
renderFooter();
})();
