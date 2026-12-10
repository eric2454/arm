/* Interface translations. Stored license types and user data keep their original values. */
(function () {
'use strict';
var entries = [
['Контроль системы','Жүйені тексеру','System checks'],
['Данные проекта · API + SQLite','Жоба деректері · API + SQLite','Project data · API + SQLite'],
['Данные текущего браузера','Осы браузердің деректері','Current browser data'],
['Проверить данные','Деректерді тексеру','Check data'],
['Сохранение настроек…','Параметрлер сақталуда…','Saving settings…'],
['Настройки сохранены','Параметрлер сақталды','Settings saved'],
['Лабораторная работа №8','№8 зертханалық жұмыс','Laboratory work No. 8'],
['Интеграционное, нагрузочное и безопасностное тестирование системы учёта лицензий ПО кафедры.','Кафедраның БҚ лицензияларын есепке алу жүйесін интеграциялық, жүктемелік және қауіпсіздік тұрғысынан тестілеу.','Integration, load and security testing of the department software license management system.'],
['Локальная демонстрация','Жергілікті демо','Local demonstration'],
['Данные загружаются с сервера. Администратор изменяет записи; зарегистрированный пользователь просматривает лицензии, установки и бюджет.','Деректер серверден жүктеледі. Әкімші жазбаларды өзгертеді; тіркелген пайдаланушы лицензияларды, орнатуларды және бюджетті қарай алады.','Data is loaded from the server. Administrators edit records; registered users can view licenses, installations and the budget.'],
['Для API и SQLite запустите python app.py и откройте http://127.0.0.1:5000. Этот файл использует отдельные данные браузера.','API және SQLite үшін python app.py іске қосып, http://127.0.0.1:5000 мекенжайын ашыңыз. Бұл файл браузердегі бөлек деректерді пайдаланады.','To use the API and SQLite, run python app.py and open http://127.0.0.1:5000. This file uses separate browser data.'],
['Архитектура и обмен данными','Архитектура және деректер алмасу','Architecture and data flow'],
['Интерфейс','Интерфейс','Interface'],
['JSON · Bearer-сессия','JSON · Bearer сессиясы','JSON · Bearer session'],
['Валидация · роли · аудит','Валидация · рөлдер · аудит','Validation · roles · audit'],
['Транзакции · внешние ключи','Транзакциялар · сыртқы кілттер','Transactions · foreign keys'],
['Лицензии → установки','Лицензиялар → орнатулар','Licenses → installations'],
['01 · Интеграция','01 · Интеграция','01 · Integration'],
['Настоящие HTTP-запросы к тестовому серверу проверяют полный цикл записи: создание, чтение, изменение и удаление.','Тест серверіне жіберілген нақты HTTP сұраныстары жазбаның толық циклін тексереді: жасау, оқу, өзгерту және жою.','Real HTTP requests to the test server verify the complete record lifecycle: create, read, update and delete.'],
['Операция','Әрекет','Operation'],
['Ожидаемый HTTP','Күтілетін HTTP коды','Expected HTTP'],
['Ошибочный запрос','Қате сұраныс','Invalid request'],
['02 · Целостность базы','02 · Деректер қорының тұтастығы','02 · Database integrity'],
['Проверяются сохранение записей, каскадное удаление установок и откат транзакции при нарушении обязательного поля. Каждый тест использует временную базу.','Жазбалардың сақталуы, орнатулардың каскадты жойылуы және міндетті өріс талабы бұзылғанда транзакцияның кері қайтарылуы тексеріледі. Әр тест уақытша деректер қорын пайдаланады.','Checks cover record persistence, cascading installation deletion and transaction rollback when a required field is invalid. Each test uses a temporary database.'],
['Фактические ответы API и результаты тестов сохраняются в папке reports.','API-дің нақты жауаптары мен тест нәтижелері reports қалтасында сақталады.','Actual API responses and test results are saved in the reports folder.'],
['03 · Нагрузка','03 · Жүктеме','03 · Load testing'],
['Пользователи','Пайдаланушылар','Users'],
['Продолжительность','Ұзақтығы','Duration'],
['1 минута','1 минут','1 minute'],
['2 минуты','2 минут','2 minutes'],
['3 минуты','3 минут','3 minutes'],
['Locust измеряет время ответа, throughput и ошибки. psutil отдельно измеряет CPU и RAM серверного процесса.','Locust жауап беру уақытын, өткізу қабілетін және қателерді өлшейді. psutil сервер процесінің CPU және RAM қолданысын бөлек өлшейді.','Locust measures response time, throughput and errors. psutil separately measures the server process CPU and RAM usage.'],
['04 · Безопасность','04 · Қауіпсіздік','04 · Security'],
['Пустой и слабый пароль отклоняются.','Бос және әлсіз құпиясөз қабылданбайды.','Empty and weak passwords are rejected.'],
['Неверный логин не создаёт сессию.','Қате логинмен сессия ашылмайды.','An incorrect login does not create a session.'],
['Защищённый API требует авторизации.','Қорғалған API авторизацияны талап етеді.','Protected API endpoints require authorization.'],
['Неправильный JSON возвращает 400.','Қате JSON үшін 400 коды қайтарылады.','Invalid JSON returns 400.'],
['Пользователь не выполняет действия администратора.','Қарапайым пайдаланушы әкімші әрекеттерін орындай алмайды.','Regular users cannot perform administrator actions.'],
['Пароли хешируются на сервере; SQL использует параметры; ответы и аудит не содержат пароль или токен.','Құпиясөздер серверде хештеледі; SQL параметрлерді қолданады; жауаптар мен аудитте құпиясөз немесе токен болмайды.','Passwords are hashed on the server; SQL uses parameters; responses and audit records contain no passwords or tokens.'],
['05 · Автоматическая проверка','05 · Автоматты тексеру','05 · Automated checks'],
['GitHub Actions запускает pytest и Bandit при push и pull request, затем сохраняет отчёты как артефакты.','GitHub Actions push және pull request кезінде pytest пен Bandit іске қосып, есептерді артефакт ретінде сақтайды.','GitHub Actions runs pytest and Bandit on push and pull request, then saves the reports as artifacts.'],
['Конфигурация: .github/workflows/test.yml. Запуск на GitHub появится после загрузки проекта в репозиторий.','Баптау файлы: .github/workflows/test.yml. GitHub-тағы іске қосу жоба репозиторийге жүктелгеннен кейін пайда болады.','Configuration: .github/workflows/test.yml. GitHub runs will appear after the project is pushed to a repository.'],
['06 · Отчёт и доказательства','06 · Есеп және дәлелдер','06 · Report and evidence'],
['Сводный отчёт содержит архитектуру, найденные ошибки, фактические результаты API, тестов и нагрузки, а также ограничения проверки.','Жиынтық есепте архитектура, табылған қателер, API, тесттер мен жүктеменің нақты нәтижелері және тексерудің шектеулері берілген.','The summary report includes the architecture, discovered defects, actual API, test and load results, and verification limitations.'],
['Открыть отчёт','Есепті ашу','Open report'],
['Для повторной проверки используйте команды из README.md и docs/load-testing.md.','Қайта тексеру үшін README.md және docs/load-testing.md файлдарындағы командаларды пайдаланыңыз.','To repeat verification, use the commands in README.md and docs/load-testing.md.'],
['Автотесты пройдены','Автотесттер өтті','Automated tests passed'],
['Покрытие Python','Python кодының қамтылуы','Python coverage'],
['Находки Bandit','Bandit тапқан осалдықтар','Bandit findings'],
['Сценарии нагрузки','Жүктеме сценарийлері','Load scenarios'],
['Сохранённые результаты: ','Сақталған нәтижелер: ','Saved results: '],
['Нет связи с сервером. Проверьте, что python app.py запущен.','Сервермен байланыс жоқ. python app.py іске қосылғанын тексеріңіз.','Cannot connect to the server. Check that python app.py is running.'],
['Сессия истекла. Войдите снова.','Сессия мерзімі аяқталды. Қайта кіріңіз.','Your session has expired. Sign in again.'],
['Войдите в систему','Жүйеге кіріңіз','Sign in to continue'],
['Изменять данные может только администратор','Деректерді тек әкімші өзгерте алады','Only administrators can change data'],
['Введите пароль','Құпиясөзді енгізіңіз','Enter your password'],
['Пароль: 10–128 символов, заглавная и строчная буква, цифра','Құпиясөз: 10–128 таңба, бас және кіші әріп, цифр','Password: 10–128 characters, uppercase and lowercase letters, and a digit'],
['Пароль: 10–128 символов, заглавная и строчная латинская буква, цифра','Құпиясөз: 10–128 таңба, бас және кіші латын әрпі, цифр','Password: 10–128 characters, uppercase and lowercase Latin letters, and a digit'],
['Ошибка запроса: ','Сұраныс қатесі: ','Request failed: '],
['Изменения сохранены на сервере','Өзгерістер серверде сақталды','Changes saved on the server'],
['Проверьте количество и цену','Саны мен бағасын тексеріңіз','Check the quantity and price'],
['Сохранить','Сақтау','Save'],
['Отмена','Бас тарту','Cancel'],
['Invalid or expired session','Сессия жарамсыз немесе мерзімі аяқталған','Invalid or expired session'],
['Registration cannot assign privileged roles','Тіркелу кезінде әкімші рөлін тағайындауға болмайды','Registration cannot assign privileged roles'],
['A valid JSON object is required','Дұрыс JSON объектісі қажет','A valid JSON object is required'],
['A non-empty JSON object is required','Бос емес JSON объектісі қажет','A non-empty JSON object is required'],
['Login must contain 3 to 64 letters, digits, dots, underscores or hyphens','Логин 3–64 әріптен, цифрдан, нүктеден, астын сызу белгісінен немесе дефистен тұруы керек','Login must contain 3 to 64 letters, digits, dots, underscores or hyphens'],
['Login must contain 1 to 64 characters','Логин 1–64 таңбадан тұруы керек','Login must contain 1 to 64 characters'],
['Name must contain 1 to 120 characters','Аты-жөні 1–120 таңбадан тұруы керек','Name must contain 1 to 120 characters'],
['Name must contain 1 to 200 characters','Атау 1–200 таңбадан тұруы керек','Name must contain 1 to 200 characters'],
['Room must contain 1 to 80 characters','Аудитория атауы 1–80 таңбадан тұруы керек','Room must contain 1 to 80 characters'],
['Login contains invalid characters','Логинде рұқсат етілмеген таңбалар бар','Login contains invalid characters'],
['Name contains invalid characters','Атауда рұқсат етілмеген таңбалар бар','Name contains invalid characters'],
['Room contains invalid characters','Аудитория атауында рұқсат етілмеген таңбалар бар','Room contains invalid characters'],
['Total must be an integer between 1 and 9007199254740991','Лицензия саны 1 мен 9007199254740991 аралығындағы бүтін сан болуы керек','License quantity must be an integer between 1 and 9007199254740991'],
['Count must be an integer between 1 and 9007199254740991','Көшірме саны 1 мен 9007199254740991 аралығындағы бүтін сан болуы керек','Copy quantity must be an integer between 1 and 9007199254740991'],
['License ID must be an integer between 1 and 9007199254740991','Лицензия идентификаторы 1 мен 9007199254740991 аралығындағы бүтін сан болуы керек','License ID must be an integer between 1 and 9007199254740991'],
['Warning days must be an integer between 1 and 3650','Ескерту мерзімі 1 мен 3650 аралығындағы бүтін күн саны болуы керек','Warning days must be an integer between 1 and 3650'],
['Budget months must be an integer between 1 and 60','Бюджет кезеңі 1 мен 60 аралығындағы бүтін ай саны болуы керек','Budget months must be an integer between 1 and 60'],
['Type must be Подписка or Бессрочная','Лицензия түрі жазылым немесе мерзімсіз болуы керек','License type must be Subscription or Perpetual'],
['Price must be a finite non-negative number at most 1000000000000','Баға 1000000000000 мәнінен аспайтын шекті, теріс емес сан болуы керек','Price must be a finite non-negative number at most 1000000000000'],
['Expiry must be an ISO date or an empty string','Аяқталу мерзімі ISO пішіміндегі күн немесе бос жол болуы керек','Expiry must be an ISO date or an empty string'],
['A valid ISO expiry date is required for subscriptions','Жазылым үшін ISO пішіміндегі дұрыс аяқталу күні қажет','A valid ISO expiry date is required for subscriptions'],
['Perpetual licenses must have an empty expiry','Мерзімсіз лицензияның аяқталу күні бос болуы керек','Perpetual licenses must have an empty expiry'],
['The operation violates data integrity','Әрекет деректер тұтастығын бұзады','The operation violates data integrity'],
['Database temporarily unavailable','Деректер қоры уақытша қолжетімсіз','Database temporarily unavailable'],
['Internal server error','Сервердің ішкі қатесі','Internal server error'],
['License not found','Лицензия табылмады','License not found'],
['Installation not found','Орнату табылмады','Installation not found'],
['User not found','Пайдаланушы табылмады','User not found'],
['Лабораторная №8','Зертханалық жұмыс №8','Lab work No. 8'],
['Пароль (от 10 символов: A–Z, a–z, 0–9)','Құпиясөз (кемінде 10 таңба: A–Z, a–z, 0–9)','Password (10+ characters: A–Z, a–z, 0–9)'],
['Серверный режим · логин admin · пароль задан при первом запуске сервера. Регистрация даёт доступ для просмотра.','Серверлік режим · логин admin · құпиясөз серверді алғаш іске қосқанда беріледі. Тіркелген пайдаланушы деректерді қарай алады.','Server mode · login admin · password chosen at first launch. Registered users have read access.'],
['Здравствуйте! Я ассистент кафедры. Спросите про сроки лицензий, бюджет, установки, конкретное ПО (например, MATLAB) или класс (например, «что в классе 101»).','Сәлеметсіз бе! Мен кафедра көмекшісімін. Лицензия мерзімдері, бюджет, орнатулар, нақты БҚ (мысалы, MATLAB) немесе аудитория (мысалы, «101 аудиторияда не бар») туралы сұраңыз.','Hello! I am the department assistant. Ask about license expiry dates, budget, installations, a software product (e.g. MATLAB), or a classroom (e.g. “what is in classroom 101”).'],
['Не совсем понял вопрос. Попробуйте: «что скоро истекает», «сколько нужно денег», «расскажи про MATLAB» или «что в классе 101».','Сұрақты түсінбедім. «Жақында не аяқталады», «қанша қаражат керек», «MATLAB туралы айт» немесе «101 аудиторияда не бар» деп сұрап көріңіз.','I did not understand. Try “what expires soon”, “how much money is needed”, “tell me about MATLAB”, or “what is in classroom 101”.'],
['Проблем не найдено, все лицензии в порядке.','Мәселе табылмады, барлық лицензиялар жарамды.','No issues found; all licenses are in order.'],
['Нужно обратить внимание:','Назар аударыңыз:','Needs attention:'],['Срок не ограничен.','Мерзімі шектелмеген.','No expiry date.'],['До окончания:','Аяқталуына дейін:','Until expiry:'],['за лицензию.','бір лицензия үшін.','per license.'],['подписка','жазылым','subscription'],['бессрочная','мерзімсіз','perpetual'],['цена','бағасы','price'],['В классе ','Аудиторияда ','In classroom '],['установок нет.','орнатулар жоқ.','no installations.'],[' шт.',' дана',' units'],['На ближайшие ','Алдағы ','For the next '],['нужно ','қажет: ','required: '],['Подробный расчёт — в разделе «Бюджет».','Толық есеп «Бюджет» бөлімінде.','See the Budget section for details.'],['В учёте ','Есепте: ','Tracked: '],['всего лицензий:','барлық лицензия:','total licenses:'],['установлено копий:','орнатылған көшірме:','installed copies:'],['при ','барлығы: ','out of '],['лицензиях','лицензия','licenses'],
['Учёт лицензий ПО','БҚ лицензияларын есепке алу','Software license management'],
['АРМ кафедры: MATLAB, AutoCAD, Компас-3D и другое','Кафедраның АЖО: MATLAB, AutoCAD, Компас-3D және басқалар','Department workstation: MATLAB, AutoCAD, Kompas-3D and more'],
['Система учёта лицензий на специализированное ПО кафедры','Кафедраның арнайы бағдарламалары лицензияларын есепке алу жүйесі','Department software license management system'],
['ФИО (например, Иванов И.И.)','Аты-жөні (мысалы, Әлиев А.А.)','Full name (e.g. John Smith)'],
['Пароль (минимум 4 символа)','Құпиясөз (кемінде 4 таңба)','Password (at least 4 characters)'],
['Повторите пароль','Құпиясөзді қайталаңыз','Repeat password'],
['Демо-доступ: логин','Демо: логин','Demo access: login'],
['Неверный логин или пароль','Логин немесе құпиясөз қате','Incorrect login or password'],
['Введите ФИО и логин (от 3 символов)','Аты-жөніңізді және логинді енгізіңіз (кемінде 3 таңба)','Enter your name and login (at least 3 characters)'],
['Пароль слишком короткий','Құпиясөз тым қысқа','Password is too short'],['Пароли не совпадают','Құпиясөздер сәйкес келмейді','Passwords do not match'],['Такой логин уже занят','Бұл логин бос емес','This login is already taken'],
['Зарегистрироваться','Тіркелу','Register'],['Регистрация','Тіркелу','Registration'],['Войти','Кіру','Sign in'],['Вход','Кіру','Sign in'],['Логин','Логин','Login'],['пароль','құпиясөз','password'],
['Добро пожаловать,','Қош келдіңіз,','Welcome,'],['Администратор кафедры','Кафедра әкімшісі','Department administrator'],
['Предупреждения и сводка','Ескертулер мен қорытынды','Alerts and summary'],['Сроки, цены, статусы','Мерзімдер, бағалар, күйлер','Dates, prices and statuses'],['Копии по классам','Аудиториялардағы көшірмелер','Copies by classroom'],['План закупок ПО','БҚ сатып алу жоспары','Software purchasing plan'],['Ответы на вопросы по данным','Деректер бойынша сұрақтарға жауаптар','Answers about your data'],
['Ближайшие сроки и стоимость продления всех мест. Просроченные подписки — в начале списка.','Ең жақын мерзімдер және барлық орындарды ұзарту құны. Мерзімі өткен жазылымдар тізімнің басында.','Upcoming dates and renewal costs for all seats. Overdue subscriptions appear first.'],
['Подписок пока нет','Әзірге жазылымдар жоқ','No subscriptions yet'],['Добавьте ПО для расчёта','Есептеу үшін БҚ қосыңыз','Add software to calculate availability'],['Открыть бюджет','Бюджетті ашу','Open budget'],['Открыть установки','Орнатуларды ашу','Open installations'],['Календарь продлений','Ұзарту күнтізбесі','Renewal calendar'],['Резерв лицензий','Бос лицензиялар','Available licenses'],['Занято / всего','Қолданыста / барлығы','Used / total'],['Сверх лимита:','Шектен асқан:','Over limit:'],['Свободно:','Бос:','Available:'],['Просрочено','Мерзімі өткен','Overdue'],['Сегодня','Бүгін','Today'],['Через ','Кейін: ','In '],[' дн.',' күн',' days'],
['Сменить тему','Тақырыпты ауыстыру','Switch theme'],['Главная','Басты бет','Home'],['Обзор','Шолу','Overview'],['Лицензии ПО','БҚ лицензиялары','Software licenses'],['Лицензии','Лицензиялар','Licenses'],['Установки в классах','Аудиториялардағы орнатулар','Classroom installations'],['Установки','Орнатулар','Installations'],['Бюджет','Бюджет','Budget'],['Ассистент','Көмекші','Assistant'],['Выйти','Шығу','Sign out'],
['видов ПО в учёте','БҚ түрі есепте','software products tracked'],['видов ПО','БҚ түрі','software products'],['требуют внимания','назар аударуды қажет етеді','issues need attention'],['бюджет на','бюджет кезеңі:','budget for'],[' мес.',' ай',' months'],['скоро истекают','жақында аяқталады','expiring soon'],['истекли','мерзімі өткен','expired'],['превышен лимит копий','көшірме шегі асқан','copy limit exceeded'],['Предупреждения','Ескертулер','Alerts'],['Проблем не найдено','Мәселе табылмады','No issues found'],['Предупреждать за','Алдын ала ескерту:','Notify before'],['дней до окончания','күн қалғанда','days before expiry'],
['Заполните название, количество и цену','Атауын, санын және бағасын енгізіңіз','Enter the name, quantity and price'],['Для подписки укажите дату окончания','Жазылымның аяқталу күнін көрсетіңіз','Enter an expiry date for the subscription'],['Удалить лицензию и её установки?','Лицензия мен оның орнатуларын жою керек пе?','Delete this license and its installations?'],
['Добавить ПО','БҚ қосу','Add software'],['Название ПО','БҚ атауы','Software name'],['Кол-во лицензий','Лицензия саны','License quantity'],['Цена за 1 шт, ₸','Біреуінің бағасы, ₸','Unit price, ₸'],['Дата окончания','Аяқталу күні','Expiry date'],['Поиск по названию','Атауы бойынша іздеу','Search by name'],['Скачать CSV','CSV жүктеу','Download CSV'],['Скопировать таблицу','Кестені көшіру','Copy table'],['Установлено / куплено','Орнатылған / сатып алынған','Installed / purchased'],['Скоро истекает','Жақында аяқталады','Expiring soon'],['Бессрочная','Мерзімсіз','Perpetual'],['Бессрочно','Мерзімсіз','Perpetual'],['Подписка','Жазылым','Subscription'],['Истекла','Мерзімі өткен','Expired'],['Действует','Белсенді','Active'],['Продление','Ұзарту','Renewal'],['Окончание','Аяқталуы','Expiry'],['Удалить','Жою','Delete'],['Добавить','Қосу','Add'],['Статус','Күйі','Status'],['Цена','Бағасы','Price'],['Дней','Күн','Days'],['Тип','Түрі','Type'],
['Выберите ПО, введите класс и количество','БҚ таңдап, аудиторияны және санын енгізіңіз','Select software, enter a classroom and quantity'],['Добавить установку','Орнатуды қосу','Add installation'],['Класс (например, 101)','Аудитория (мысалы, 101)','Classroom (e.g. 101)'],['Кол-во копий','Көшірме саны','Copy quantity'],['Загрузка лицензий','Лицензиялардың қолданылуы','License utilization'],['Список установок','Орнатулар тізімі','Installation list'],['Класс ','Аудитория ','Classroom '],[' из ',' / ',' of '],['Копий','Көшірме','Copies'],['Где','Орны','Location'],
['Планирование бюджета','Бюджетті жоспарлау','Budget planning'],['Продление подписки','Жазылымды ұзарту','Subscription renewal'],['Докупить лицензии','Қосымша лицензия сатып алу','Buy additional licenses'],['Закупки не требуются','Сатып алу қажет емес','No purchases required'],['Планировать на','Жоспарлау кезеңі:','Plan for'],['вперёд','алға','ahead'],['Итого к закупке:','Жалпы сатып алу құны:','Total purchasing cost:'],['Зачем','Мақсаты','Purpose'],['Кол-во','Саны','Quantity'],['Сумма','Сома','Amount'],
['Таблица скопирована, её можно вставить в Excel','Кесте көшірілді, оны Excel-ге қоюға болады','Table copied; paste it into Excel'],['Не удалось скопировать','Көшіру мүмкін болмады','Could not copy'],['Задайте вопрос...','Сұрақ қойыңыз...','Ask a question...'],['Отправить','Жіберу','Send'],
['Что скоро истекает?','Жақында не аяқталады?','What expires soon?'],['Сколько нужно денег на закупку?','Сатып алуға қанша қаражат керек?','How much money is needed for purchases?'],['Где превышен лимит?','Қай жерде шек асқан?','Where is the limit exceeded?'],['Сколько всего лицензий?','Барлығы қанша лицензия бар?','How many licenses are there?'],
['лицензия истекла','лицензия мерзімі аяқталды','license expired'],['дн. назад','күн бұрын','days ago'],['подписка закончится через','жазылым аяқталуына қалды:','subscription expires in'],['истекает через','аяқталуына қалды:','expires in'],['установлено','орнатылған','installed'],['куплено','сатып алынған','purchased'],['копий при','көшірме, бар лицензия:','copies; licenses:'],['лицензиях (лишних:','(артық:','(extra:'],['копий','көшірме','copies'],['ПО','БҚ','Software']
];
var lang='ru';try{lang=localStorage.getItem('lic_lang')||'ru';}catch(e){}if(!/^(ru|kk|en)$/.test(lang))lang='ru';
var lookup=Object.create(null);entries.forEach(function(e){lookup[e[0]]=e;});
var pattern=new RegExp(entries.map(function(e){return e[0];}).sort(function(a,b){return b.length-a.length;}).map(function(k){return k.replace(/[.*+?^${}()|[\]\\]/g,'\\$&');}).join('|'),'g');
function tr(text){return lang==='ru'?text:text.replace(pattern,function(key){return lookup[key][lang==='kk'?1:2];});}
var sources=new WeakMap();
function updateText(node){var saved=sources.get(node);if(!saved||node.nodeValue!==saved.output)saved={source:node.nodeValue};var output=tr(saved.source);saved.output=output;sources.set(node,saved);if(node.nodeValue!==output)node.nodeValue=output;}
function translate(){
 observer.disconnect();
 var walker=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);var node;
 while((node=walker.nextNode())){
  if(node.parentElement.closest('script,style,#languagePicker'))continue;
  // Names entered by users and product names remain unchanged.
  var raw=sources.get(node);var value=(raw?raw.source:node.nodeValue).trim();
  if(db.licenses.some(function(l){return l.name===value;})||db.users.some(function(u){return u.name===value;}))continue;
  updateText(node);
 }
 document.querySelectorAll('[placeholder],[title],[aria-label]').forEach(function(el){['placeholder','title','aria-label'].forEach(function(attr){if(!el.hasAttribute(attr))return;var key='data-i18n-'+attr;if(!el.hasAttribute(key))el.setAttribute(key,el.getAttribute(attr));el.setAttribute(attr,tr(el.getAttribute(key)));});});
 document.documentElement.lang=lang;document.title=tr('Учёт лицензий ПО')+' — '+({ru:'Кафедра',kk:'Кафедра',en:'Department'}[lang]);
 document.querySelectorAll('.language-select').forEach(function(el){el.value=lang;});
 observer.observe(document.body,{childList:true,subtree:true,characterData:true});
}
// Explicit option values keep the persisted data model independent of language.
document.querySelectorAll('option').forEach(function(o){if(!o.hasAttribute('value'))o.value=o.textContent;});
var originalRender=window.render;window.render=function(){originalRender();document.querySelectorAll('option').forEach(function(o){if(!o.hasAttribute('value'))o.value=o.textContent;});translate();};
var originalAnswer=window.answer;
window.answer=function(text){
 var normalized=text.toLowerCase();
 normalized=normalized.replace(/budget|money|cost|purchase|бюджет|қаражат|сатып ал|ақша/g,' закупка ')
 .replace(/expire|expiry|expiration|мерзім|аяқтал/g,' срок ')
 .replace(/limit|exceed|шек|артық/g,' лимит ')
 .replace(/classroom|room|аудитория|кабинет/g,' класс ')
 .replace(/how many|total|қанша|барлығы/g,' сколько ');
 return originalAnswer(normalized);
};
var originalAlert=window.alert,originalConfirm=window.confirm;window.alert=function(t){originalAlert.call(window,tr(t));};window.confirm=function(t){return originalConfirm.call(window,tr(t));};
var picker=document.createElement('div');picker.id='languagePicker';picker.innerHTML='<label for="siteLanguage">Тіл / Язык / Language</label><select id="siteLanguage" class="language-select"><option value="kk">Қазақша</option><option value="ru">Русский</option><option value="en">English</option></select>';document.body.appendChild(picker);
picker.querySelector('select').addEventListener('change',function(){lang=this.value;try{localStorage.setItem('lic_lang',lang);}catch(e){}translate();});
var style=document.createElement('style');style.textContent='#languagePicker{position:fixed;right:16px;top:12px;z-index:20;display:flex;align-items:center;gap:8px;padding:6px 10px;background:var(--card);color:var(--text);border:1px solid var(--line);border-radius:10px;box-shadow:0 3px 12px #0001;font-size:12px}#languagePicker select{padding:5px}main{padding-top:72px}#auth{padding-top:80px}@media(max-width:760px){#app aside{padding-top:72px}main{padding-top:20px}#languagePicker{right:8px;top:8px}}';document.head.appendChild(style);
var observer=new MutationObserver(translate);translate();
})();
