# PIP Protocol — FAQ

Відповіді на найчастіші запитання. Без технічного жаргону.  
Answers to the most common questions. No technical jargon.

> Детальні технічні пояснення → `spec/v2.2/PIP_Specification_v2_2.md`  
> Простий старт → `README_UA.md` / `README_EN.md`

---

## ⚠️ Що працює вже сьогодні, а що ще ні

Щоб не витрачати ваш час на очікування від того, чого поки немає:

| | Стан |
|---|---|
| Створити ключ, PID і підписаний фід | ✅ **працює** — у браузері (PIP Studio) або через `scripts/` |
| Перевірити чужий фід локально — PID, підпис, ланцюг версій | ✅ **працює**, без інтернету й без сервера |
| Опублікувати фід на своєму домені (`/.well-known/pip/`) + DNS TXT | ✅ **працює** — уже зроблено на реальному каталозі (`pilot/floksipet`) |
| Дилер забирає фід виробника і синхронізує дані | ✅ **працює** — референс-код і гайд є |
| **Публічний індекс openpip.org**: пошук за PID, `GET /p/{pid}`, `/verify`, реєстрація за email, рівні доступу, Web Trust | ⏳ **Фаза 2 — ще не запущено.** Домен поки не зареєстровано |

Тобто **протокол працює вже зараз** — між виробником і дилером, без посередника. **Централізованого пошуку ще немає.**
Усе, що нижче описує звернення до `openpip.org`, стосується Фази 2 — це план, а не наявний сервіс.
Актуальний стан → [`ROADMAP.md`](ROADMAP.md).

---

## 🇺🇦 Українська

### Загальні питання

**Що таке PIP і що таке PID?**  
PIP (Product Identity Protocol) — це система. PID (Product Identity number) — це конкретний 16-символьний номер який отримує кожен товар. Як номерний знак на машині — тільки для будь-якого товару у світі.

**Це безкоштовно?**  
Так. Сам протокол безкоштовний назавжди й за визначенням: PID ви генеруєте самі на своєму комп'ютері, фід підписуєте своїм ключем, публікуєте де хочете. Ніхто не виставляє рахунок за математику — платити просто нема кому. Специфікація і референс-реалізації відкриті (див. `LICENSE`).

Окреме питання — **майбутній публічний індекс** (Фаза 2). Базове індексування планується безкоштовним; специфікація (§17.3) допускає, що частина сервісів індексу може стати платною для покриття інфраструктури. Це рішення оператора конкретного індексу, а не властивість протоколу: якщо будь-який індекс стане платним, ваші PID і фіди від цього не залежать — вони працюють без нього, і будь-хто може підняти власний.

**Чим PIP відрізняється від штрихкоду або QR-коду?**  
Штрихкод (EAN/GTIN) і QR — це способи зберігати і сканувати числа. Вони нічого не говорять про те чи ці числа справжні і чи відповідають вони конкретному виробнику. PID — це число що математично прив'язане до виробника. Підробити його неможливо. QR-код або штрихкод може містити PID — тоді він стає верифікованим.

**Навіщо мені PIP якщо у мене вже є сторінка на Prom.ua або Rozetka?**  
Ваша сторінка на маркетплейсі — це оренда. Маркетплейс може змінити опис, прибрати фото, або закрити картку. PID — це ваша власність. Навіть якщо Prom.ua зникне завтра, PID вашого товару залишається і всі хто його знає можуть знайти ваші дані.

**Що якщо openpip.org закриється?**  
Система продовжить працювати. PIP децентралізований — будь-хто може запустити власний індекс. Алгоритм PIDs математичний і не залежить від жодного сервера. Це як DNS — якщо один провайдер закривається, інтернет не зупиняється.

Найпростіший доказ цього — те, що індексу **ще й не існує**, а протокол уже працює: реальний каталог на 661 товар підписаний, опублікований і перевіряється будь-ким без будь-якого сервера (`pilot/floksipet`).

**Хто може зареєструвати PID?**  
Будь-хто, і **сьогодні для цього не потрібно нікуди звертатися** — ані email, ані акаунт, ані дозвіл. PID виводиться математично з вашого ключа: згенерували ключ, обрали `nonce` — PID уже ваш. У цьому й суть: «реєстратора» не існує.

Рівні доступу (email → підтвердження домену → верифікація компанії через ЄДРПОУ/GS1) — це майбутні правила **індексу** (§17): скільки PID на день він прийме від вас і чий пріоритет вище у спорі. До самої можливості створити й підписати PID вони стосунку не мають.

---

### Для виробників і продавців

**Скільки часу займає реєстрація?**  
Чесно, за етапами:

- **Створити ключ і перший підписаний фід** — 5–15 хвилин у PIP Studio, без коду й без реєстрації.
- **Опублікувати його так, щоб інші могли перевірити** — залежить від того, чи маєте ви сайт. Файли треба покласти в папку `вашдомен/.well-known/pip/` — тобто потрібен доступ до свого вебсервера. Якщо сайту немає — безкоштовний GitHub Pages, але це вже вимагає акаунта GitHub і години-двох на перший раз.
- **Тисячі товарів** — імпорт CSV/XML, дивіться `pilot/floksipet/build.py`: реальний каталог на 661 товар збирається й підписується однією командою.

Отже «5 хвилин» — це чесно про створення фіду, але не про публікацію, якщо у вас немає власного домену.

**Скільки часу це забиратиме потім? Що треба робити регулярно?**  
Найчастіше питання після «скільки коштує» — і відповідь коротка: **регулярного обов'язку немає.**

Опублікований фід не «протухає». Він лишається валідним і перевіряється роками без жодних дій з вашого боку. Робота з'являється тільки тоді, коли **ви щось змінили**:

| Подія | Що зробити | Скільки це |
|---|---|---|
| Змінили ціну, опис, фото | перезібрати й перевипустити фід цього товару | хвилини, автоматизується |
| Змінили вагу/розмір/GTIN | те саме, але зростає `pip:vid` | хвилини |
| Додали товар | новий файл + оновити покажчик | хвилини |
| Зняли товар з продажу | `pip:status: "deprecated"` | хвилини |
| **Нічого не змінилось** | **нічого** | — |

Якщо у вас магазин на 20 позицій і ви міняєте щось раз на місяць — це кілька хвилин на місяць. Якщо каталог на тисячі позицій — збірку варто автоматизувати (див. `pilot/floksipet/build.py`), і тоді це не забирає часу взагалі: фід перезбирається тією ж командою, що й вивантаження каталогу.

**Що НЕ потребує вашої уваги:** дилери самі опитують ваш покажчик і бачать, що змінилось; погоджувати з ними нічого не треба. Ключ не має «терміну дії». Домен підтверджується один раз.

**Єдина справді регулярна річ — резервна копія приватного ключа.** Це не щомісячна робота, а одноразова дія, яку варто зробити правильно (див. нижче).

**Хто у компанії має тримати приватний ключ?**  
Чесна відповідь: **протокол цього поки не вирішує**, і це відома прогалина.

Для однієї людини все просто — ключ у вас, зробіть дві резервні копії. Але щойно з'являється компанія, виникають питання, на які специфікація відповіді не має:

- хто саме має доступ до ключа;
- що робити при звільненні цієї людини;
- чи можна дати відділу право підписувати **частину** каталогу, не віддаючи головний ключ;
- як підписувати з CI, не кладучи ключ у репозиторій.

Делегування підпису (підключі з обмеженими правами) у протоколі **немає**. Що є вже зараз:

- **Кілька ключів на один домен** — DNS може ручатися одразу за кілька ключів, тож різні лінійки чи підрозділи можуть мати власні. Це половина розв'язку: розділити можна, обмежити права підключа — ні.
- **Ротація ключа** (§30) — якщо ключ скомпрометовано або втрачено.

**Практична рекомендація для компанії на сьогодні:** тримайте ключ у менеджері секретів (HashiCorp Vault, AWS/GCP Secrets Manager) або на апаратному носії, підписуйте з CI, який дістає ключ на час збірки й не логує його. Доступ — мінімум людей, з журналом. Це загальна практика роботи з ключами підпису, не специфічна для PIP.

**Хто контролює інформацію про мій товар?**  
Тільки ви. Інформація підписана вашим ключем. Жоден магазин, маркетплейс або навіть openpip.org не може змінити дані підписані вашим ключем. Це як нотаріально завірений документ — підробити неможливо.

**Магазин написав неправильні характеристики мого товару. Що робити?**  
Магазини пишуть власні «лістинги» — ціни і наявність. Але характеристики товару (вага, розміри, матеріал) беруться тільки з вашого підписаного фіду. Якщо магазин показує неправильні характеристики — значить він не підключений до PIP. Ви можете це перевірити.

**Я малий підприємець і не маю сайту. Чи можу я використовувати PIP?**  
Створити ключ, PID і підписаний фід — так, без сайту, прямо в браузері. Файл лишається у вас.

А от **щоб інші могли його перевірити, фід має десь лежати за постійною адресою** — і тут без сайту складніше. Варіанти, чесно:

- **Власний домен** — найкращий шлях: фід за `/.well-known/pip/`, плюс DNS TXT як доказ, що ключ ваш.
- **GitHub Pages** — безкоштовно й дає стабільну адресу, але потрібен акаунт GitHub і трохи часу на перший раз.
- **Платформа, що хостить фіди за вас** — найзручніше для тих, хто не хоче технічних деталей. Таких платформ поки що **немає жодної**: реєстр інтеграцій (`IMPLEMENTATIONS.md`) порожній. `pform.org` працює над цим як перша дилерська сторона, але публікацію фідів за виробника ще не запущено.

Тобто сьогодні PIP найбільше дає тим, у кого вже є домен. Зняти цю вимогу — окреме завдання (див. `ROADMAP.md`), і воно свідомо в роботі, бо суперечить меті «малий на рівних із великим».

**Що якщо я продаю товар але не є виробником?**  
Якщо виробник вже зареєстрував PID — ви просто посилаєтесь на нього у своєму лістингу. Якщо PID ще немає — ви можете зареєструвати його як дистриб'ютор (рівень 1), але без права власності на товар виробника.

**Як перенести товари якщо я змінюю платформу?**  
PIDs переносити не потрібно — вони ваші і залишаються з вами. Ви просто міняєте URL де розміщений ваш підписаний фід і повідомляєте індекс через ping. Дані не губляться.

**Чи можна передати PID іншій людині або компанії?**  
Так. Це називається Voluntary Ownership Transfer (розділ 31 специфікації). Процес схожий на передачу домену — є оферта, прийняття, 30-денний захисний період.

---

### Технічні питання (без жаргону)

**Навіщо потрібна «криптографія»? Не можна просто зберігати дані в базі?**  
Можна — і так роблять усі існуючі системи. Проблема в тому що база даних має власника. Власник може змінити дані, заблокувати вас, або закритись. Математичний підпис — це як нотаріальна печатка яку перевіряє будь-хто без звернення до нотаріуса. Ніхто не може «виправити» ваш підпис.

**Що таке «хеш» і навіщо він потрібен?**  
Хеш — це математичний «відбиток» документа. Якщо документ змінити хоча б на одну букву — відбиток повністю змінюється. PIP зберігає ланцюжок відбитків усіх оновлень товару. Це означає що неможливо непомітно «переписати» минулі версії. Як незмінний журнал нотаріуса.

**Що таке «відкритий ключ» і «закритий ключ»?**  
Уявіть замок і ключ. Закритий ключ — це ключ який тільки у вас. Відкритий ключ — це замок який ви роздаєте всім. Ви підписуєте документи своїм закритим ключем. Будь-хто може перевірити підпис вашим відкритим замком — але підробити підпис без закритого ключа неможливо. Зберігайте закритий ключ як паролі від банківського рахунку.

**Мій фід буде публічним? Що саме побачать сторонні?**  
**Так, за побудовою.** Це не налаштування, а сама суть: фід тому й самодостатній, що його може прочитати й перевірити будь-хто без вашої участі. Перш ніж публікувати, варто розуміти, що саме стає видимим.

Відкрито буде **все, що ви поклали у фід**: назви, описи, фото, вага, розміри, матеріал, країна походження, GTIN, рекомендована ціна. Плюс `pip:product_nonce` — **він теж публічний і підписаний**, тож усе, що ви в нього вписали, оприлюднено назавжди.

І окремо — **метадані, які видно навіть без читання вмісту**: що у вас узагалі є PIP-каталог, скільки в ньому позицій, коли й як часто вони змінюються.

**Для більшості це не проблема, а мета** — ви для того й публікуєте, щоб вас знайшли.

**Але є випадки, де це протипоказано.** Field Registry містить `frequency_band`, `battery_capacity`, `power_w`, `voltage`, габарити й вагу. Для виробника оборонної або подвійного призначення продукції опублікований підписаний каталог таких позицій — готовий довідник для сторонніх. Частота оновлень при цьому видає темп виробництва.

**Що з цим робити — три варіанти, від найсильнішого:**

1. **Не публікувати зайве.** Фіди публікуються окремими файлами, тож ви кладете у папку рівно те, що можна показувати. Чого немає в покажчику — того не існує для зовнішнього світу. **Це найнадійніше і вже працює.**
2. **Підписати й передати закритим каналом.** Фід валідний **де завгодно** (§21.1), його не обов'язково викладати в мережу — можна передати партнеру поштою чи носієм. Дилер перевірить його тими самими інструментами.
3. **Шифрування** — коли файл мусить лежати публічно, а вміст ні. Це найслабший варіант, бо ховає вміст, але не факт, обсяг і темп. Розібрано в `prc/PRC-0005-confidential-feeds.md`.

**Одна пастка, яку легко пропустити.** PID виводиться з вашого публічного ключа і nonce. Якщо nonce похідний від артикула чи порядкового номера, сторонній може обчислити PID **неопублікованої** позиції й перевірити, чи існує файл — тобто підтвердити наявність виробу, не бачачи даних. Якщо саме існування позицій чутливе, беріть **випадковий nonce (UUID)**, а не артикул.

**Чи захищає PIP від підробки самого товару?**  
Частково — і тут важливо не переоцінити. Розрізняйте дві різні речі:

- **Підробити підпис неможливо.** Без вашого приватного ключа ніхто не створить фід, який пройде перевірку. Це математична гарантія, і вона абсолютна.
- **Скопіювати QR-код можливо.** Фальсифікатор може сфотографувати наклейку з вашого справжнього товару й надрукувати її на тисячі підробок. Скан покаже валідний підпис — бо дані справді ваші.

Тобто **підпис доводить, що дані справжні й від вас, а не що конкретна річ у руках покупця справжня.** Так само працює будь-яке маркування: голограму теж можна скопіювати.

Що PIP усе-таки дає проти підробок: покупець бачить **справжні** характеристики від виробника й одразу помічає розбіжність (вага, розмір, комплектація «не ті»); а магазин, що показує дані, не підтверджені вашим підписом, — видно одразу.

Захист на рівні конкретного екземпляра (серійні номери, виявлення того, що один код сканують у 50 містах) — це наступний рівень, який протокол поки не описує. Він додається без зміни ядра, коли буде потрібен.

**Що станеться якщо я втрачу свій ключ?**  
Це найсерйозніший ризик у всій системі, тому без прикрас.

**Без приватного ключа ви більше не можете оновлювати свої фіди.** Уже опубліковані фіди лишаються валідними назавжди — їх підпис перевіряється й далі. Але підписати нову версію нічим.

Відновлення описане у §30 і спирається на **контроль над доменом**: ви публікуєте спеціальний DNS-запис `_pip-emergency.вашдомен`, і після 24-годинного періоду очікування новий ключ приймається. Тобто домен — це ваша страховка.

**Якщо домену немає — шляху відновлення сьогодні не існує.** Процедура §30.2 вимагає або DNS, або звернення до оператора індексу, а індексу поки немає (Фаза 2). Тому:

- **Зробіть резервну копію приватного ключа одразу** — на другий носій, у менеджер паролів, у сейф. Це файл на 64 символи.
- **Підтвердьте домен**, щойно він у вас з'явиться.
- Не тримайте єдину копію на одній флешці.



**Мій товар змінився — нова упаковка, нова вага. Що робити?**  
**PID залишається той самий — він не змінюється ніколи** (інваріант I-001). Змінюється версія:

- **Змінились фізичні характеристики** (вага, розміри, GTIN, матеріал) → та сама картка отримує **новий VID** — номер версії фізичних даних (§12). Історія попередніх версій зберігається і залишається перевірюваною.
- **Змінився тільки текст, фото або рекомендована ціна** → новий `pip:seq`, VID той самий.
- **Це зовсім інший товар, а не нова версія цього** → ось тоді реєструється окремий PID, а старий можна позначити `deprecated` із посиланням на наступника (`pip:successor_pid`, §32).

Саме тому PID і порівнюють із VIN: він переживає всі оновлення товару. Якби кожна зміна ваги породжувала новий номер, ідентифікатор втратив би сенс.

---

### Питання про систему

**Хто управляє PIP?**  
Специфікація відкрита і управляється через публічний PRC (Protocol Request for Comments) процес — дивись `GOVERNANCE.md`. Зміни вносяться консенсусом. Жодна компанія не може «захопити» протокол — бо математична основа PIDs вбудована в специфікацію назавжди.

**Чи збирає PIP мої персональні дані?**  
Ні. PIP фіди містять тільки дані про товари. Ніяких імен, адрес, або особистих даних. Домен brand_owner може бути публічним (якщо ви підтверджуєте домен для рівня 2) — але це ваш вибір.

**Чи можна перевірити будь-який PID без реєстрації?**  
Так — і навіть без інтернету. Але важливо розуміти, що саме потрібно для перевірки.

**Перевірка робиться з фіду, а не з самого номера.** Маючи підписаний фід (файл `.json`), будь-хто локально перевіряє чотири речі: PID справді виведений із ключа виробника; підпис Ed25519 валідний; `feed_hash` збігається; ланцюг версій не розірваний. Жодного сервера, жодної реєстрації — інструменти в `reference/` і `scripts/`.

**Одного лише 16-символьного PID для цього не досить** — і це властивість криптографії, а не недоробка. PID — це хеш, а з хешу неможливо відновити ключ. Потрібен або сам фід, або пара `pubkey` + `nonce`. Тому:

- Є **посилання на фід** (напр. з QR-коду на упаковці) → перевіряєте самі, без будь-кого. ✅
- Є **тільки голий номер** → спершу треба десь дізнатись, де лежить фід. Для цього й потрібен індекс — а він у Фазі 2.

*(Ендпойнти `GET /p/{PID}` і `GET /verify/{pid}?pubkey=…&nonce=…` описані у §22 специфікації і належать до Фази 2. Зверніть увагу: `/verify` вимагає `pubkey` і `nonce` — з тієї самої причини.)*

---

## 🇬🇧 English

## ⚠️ What works today, and what does not yet

So you don't wait on something that isn't there:

| | Status |
|---|---|
| Create a key, a PID and a signed feed | ✅ **works** — in the browser (PIP Studio) or via `scripts/` |
| Verify someone's feed locally — PID, signature, version chain | ✅ **works**, offline and with no server |
| Publish a feed on your domain (`/.well-known/pip/`) + DNS TXT | ✅ **works** — already done on a real catalogue (`pilot/floksipet`) |
| A dealer pulls a producer's feed and syncs the data | ✅ **works** — reference code and guide exist |
| **The public openpip.org index**: search by PID, `GET /p/{pid}`, `/verify`, email sign-up, access levels, Web Trust | ⏳ **Phase 2 — not launched.** The domain is not registered yet |

In other words, **the protocol already works today** — between a producer and a dealer, with no middleman. **Centralised search does not exist yet.**
Everything below that describes calling `openpip.org` refers to Phase 2 — a plan, not a running service.
Current status → [`ROADMAP.md`](ROADMAP.md).

---

### General Questions

**What are PIP and PID?**  
PIP (Product Identity Protocol) is the system. A PID (Product Identity number) is the specific 16-character number assigned to each product. Think of it like a license plate for a car — but for any product in the world.

**Is this free?**  
Yes. The protocol itself is free permanently and by construction: you generate the PID on your own machine, sign the feed with your own key and publish it wherever you like. Nobody invoices you for mathematics — there is no one to pay. The specification and reference implementations are open (see `LICENSE`).

A separate question is the **future public index** (Phase 2). Basic indexing is intended to be free; the specification (§17.3) allows that some index services may become paid to cover infrastructure. That is a decision of whoever operates a given index, not a property of the protocol: if any index starts charging, your PIDs and feeds are unaffected — they work without it, and anyone can run their own.

**How is PIP different from a barcode or QR code?**  
Barcodes (EAN/GTIN) and QR codes are ways to store and scan numbers. They say nothing about whether those numbers are authentic or tied to a specific manufacturer. A PID is a number mathematically linked to its producer. It can't be faked. A QR code or barcode can contain a PID — then it becomes verifiable.

**Why do I need PIP if I already have a page on Amazon or Etsy?**  
Your marketplace page is rented space. The marketplace can change your description, remove photos, or close your listing. A PID belongs to you. Even if the marketplace disappears tomorrow, your product's PID remains — and anyone who knows it can find your data.

**What if openpip.org shuts down?**  
The system keeps working. PIP is decentralized — anyone can run their own index. The PID algorithm is mathematical and doesn't depend on any server. Like the internet itself — if one provider shuts down, traffic routes around it.

The simplest proof is that the index **does not exist yet** and the protocol already works: a real 661-product catalogue is signed, published and verifiable by anyone with no server involved (`pilot/floksipet`).

**Who can register a PID?**  
Anyone, and **today you do not have to approach anybody** — no email, no account, no permission. A PID derives mathematically from your key: generate a key, pick a `nonce`, and the PID is already yours. That is the whole point: there is no registrar.

Access levels (email → domain verification → company verification via GS1/LEI) are future rules of an **index** (§17): how many PIDs a day it will accept from you and whose claim ranks higher in a dispute. They have no bearing on your ability to create and sign a PID.

---

### For Manufacturers and Sellers

**How long does registration take?**  
Honestly, stage by stage:

- **Create a key and your first signed feed** — 5–15 minutes in PIP Studio, no code and no sign-up.
- **Publish it so others can verify** — depends on whether you have a website. The files have to sit in `yourdomain/.well-known/pip/`, so you need access to your own web server. No website? Free GitHub Pages works, but that already means a GitHub account and an hour or two the first time.
- **Thousands of products** — CSV/XML import; see `pilot/floksipet/build.py`, where a real 661-product catalogue is built and signed with one command.

So "5 minutes" is honest about creating the feed, but not about publishing it if you do not already have a domain.

**How much time will this take afterwards? What has to be done regularly?**  
The question everyone asks second, right after cost — and the answer is short: **there is no recurring obligation.**

A published feed does not go stale. It stays valid and verifiable for years with nothing from you. Work appears only when **you change something**:

| Event | What to do | How long |
|---|---|---|
| Price, description or photo changed | rebuild and republish that product's feed | minutes, automatable |
| Weight, size or GTIN changed | same, and `pip:vid` increments | minutes |
| New product added | one new file plus an index refresh | minutes |
| Product withdrawn | set `pip:status: "deprecated"` | minutes |
| **Nothing changed** | **nothing** | — |

A 20-item shop that changes something monthly spends a few minutes a month. A catalogue of thousands should automate the build (see `pilot/floksipet/build.py`), and then it costs nothing at all: the feed is rebuilt by the same command that exports the catalogue.

**What does not need your attention:** dealers poll your index themselves and see what changed — nothing has to be agreed with them. Keys do not expire. A domain is verified once.

**The only genuinely recurring concern is a backup of your private key** — and that is a one-off done properly, not monthly work.

**Who in a company should hold the private key?**  
The honest answer: **the protocol does not solve this yet**, and it is a known gap.

For one person it is simple — the key is yours, keep two backups. The moment a company is involved, questions appear that the specification has no answer for:

- who exactly has access to the key;
- what happens when that person leaves;
- whether a department can sign **part** of the catalogue without holding the main key;
- how to sign from CI without putting the key in the repository.

Signing delegation — subkeys with limited scope — **does not exist** in the protocol. What does exist today:

- **Several keys per domain.** DNS can vouch for more than one key, so separate product lines or divisions can each hold their own. That is half the answer: you can separate, but you cannot restrict what a subkey may sign.
- **Key rotation** (§30), if a key is compromised or lost.

**Practical recommendation for a company today:** keep the key in a secrets manager (HashiCorp Vault, AWS/GCP Secrets Manager) or on hardware, sign from CI that fetches it for the build and never logs it, and keep access to a minimum with an audit trail. This is ordinary signing-key hygiene, nothing specific to PIP.

**Who controls my product's information?**  
Only you. The data is signed with your key. No store, no marketplace, not even openpip.org can change data signed with your key. It's like a notarized document — impossible to forge.

**A store wrote wrong specs for my product. What can I do?**  
Stores write their own "listings" — prices and availability. But product specifications (weight, dimensions, material) come only from your signed feed. If a store shows wrong specs — they're not connected to PIP. You can verify this.

**I'm a small seller with no website. Can I use PIP?**  
Creating a key, a PID and a signed feed — yes, with no website, right in the browser. The file stays with you.

But **for others to verify it, the feed has to live somewhere at a stable address** — and that is harder without a site. The honest options:

- **Your own domain** — the best path: the feed under `/.well-known/pip/`, plus a DNS TXT record proving the key is yours.
- **GitHub Pages** — free and gives a stable address, but needs a GitHub account and some time the first time round.
- **A platform that hosts feeds for you** — easiest for anyone who would rather skip the technical parts. There are currently **none**: the integrations registry (`IMPLEMENTATIONS.md`) is empty. `pform.org` is working on this as the first dealer-side platform, but publishing feeds on a producer's behalf is not live yet.

So today PIP gives most to those who already have a domain. Removing that requirement is tracked separately (see `ROADMAP.md`) and is deliberately on the list, because it contradicts the goal of "a small maker on equal footing with a large one".

**What if I sell products but I'm not the manufacturer?**  
If the manufacturer already registered a PID — you simply reference it in your listing. If there's no PID yet — you can register one as a distributor (level 1), but without ownership rights on the manufacturer's product.

**How do I move products if I change platforms?**  
PIDs don't need to be moved — they're yours and stay with you. You simply change the URL where your signed feed is hosted and notify the index via ping. No data is lost.

**Can a PID be transferred to another person or company?**  
Yes. This is called Voluntary Ownership Transfer (Section 31 of the specification). The process resembles transferring a domain name — there's an offer, acceptance, and a 30-day protection period.

---

### Technical Questions (No Jargon)

**Why cryptography? Can't you just store data in a database?**  
You can — and every existing system does. The problem: a database has an owner. The owner can change data, block you, or shut down. A mathematical signature is like a notarial seal that anyone can verify without contacting the notary. Nobody can "correct" your signature.

**What's a "hash" and why does it matter?**  
A hash is a mathematical "fingerprint" of a document. Change even one letter and the fingerprint changes completely. PIP stores a chain of fingerprints for every product update. This makes it impossible to silently "rewrite" past versions. Like an immutable notary log.

**What are "public key" and "private key"?**  
Think of a lock and a key. The private key is the key only you hold. The public key is the lock you give to everyone. You sign documents with your private key. Anyone can verify your signature using your public lock — but forging the signature without the private key is impossible. Guard your private key like your banking password.

**Will my feed be public? What exactly do outsiders see?**  
**Yes, by construction.** This is not a setting but the whole point: a feed is self-sufficient precisely because anyone can read and verify it without involving you. Before publishing, it is worth knowing what becomes visible.

Everything **you put in the feed** is open: names, descriptions, photos, weight, dimensions, material, country of origin, GTIN, suggested price. Plus `pip:product_nonce` — **it is public and signed too**, so whatever you encoded in it is published permanently.

And separately, **metadata visible without reading the contents at all**: that you have a PIP catalogue, how many items are in it, and when and how often they change.

**For most publishers this is the goal, not a problem** — you publish in order to be found.

**But there are cases where it is contraindicated.** The Field Registry includes `frequency_band`, `battery_capacity`, `power_w`, `voltage`, dimensions and weight. For a defence or dual-use manufacturer, a published signed catalogue of such items is a ready-made reference for outsiders — and the update frequency discloses production tempo.

**Three options, strongest first:**

1. **Do not publish what should not be seen.** Feeds are published as separate files, so you put in the folder exactly what may be shown. What is not in the index does not exist for the outside world. **This is the most reliable and already works.**
2. **Sign it and hand it over privately.** A signed feed is valid **anywhere** (§21.1) — it need not be on the web at all; send it to a partner by mail or on media. The dealer verifies it with the same tools.
3. **Encryption** — only when the file must be public but its contents must not. It is the weakest option, because it hides contents but not existence, volume or tempo. Analysed in `prc/PRC-0005-confidential-feeds.md`.

**One easily missed trap.** A PID derives from your public key and the nonce. If the nonce is derived from an article number or a sequence, an outsider can compute the PID of an **unpublished** item and check whether the file exists — confirming the product is real without seeing any data. Where the existence of items is itself sensitive, use a **random nonce (UUID)**, not an article number.

**Does PIP protect against the product itself being counterfeited?**  
Partly — and it is important not to overstate it. Two different things:

- **The signature cannot be forged.** Without your private key nobody can produce a feed that passes verification. That guarantee is mathematical and absolute.
- **A QR code can be copied.** A counterfeiter can photograph the label on a genuine item of yours and print it on a thousand fakes. A scan will show a valid signature — because the data really is yours.

So **the signature proves the data is genuine and came from you, not that the object in the buyer's hand is genuine.** Every marking technology works this way: holograms can be copied too.

What PIP does give against counterfeits: the buyer sees the **real** specifications from the producer and immediately notices a mismatch (wrong weight, wrong size, missing parts); and a shop showing data not backed by your signature stands out at once.

Protection at the level of an individual unit (serial numbers, spotting one code being scanned in fifty cities) is the next tier, which the protocol does not describe yet. It can be added without changing the core, once it is needed.

**What happens if I lose my key?**  
This is the single most serious risk in the whole system, so plainly.

**Without the private key you can no longer update your feeds.** Feeds already published stay valid forever — their signatures keep verifying. But you have nothing to sign a new version with.

Recovery is described in §30 and rests on **control of your domain**: you publish a special `_pip-emergency.yourdomain` DNS record and, after a 24-hour cooling period, the new key is accepted. Your domain is your insurance policy.

**If you have no domain, there is no recovery path today.** The §30.2 procedure needs either DNS or an index operator to appeal to, and no index exists yet (Phase 2). Therefore:

- **Back the private key up immediately** — a second drive, a password manager, a safe. It is a 64-character file.
- **Verify your domain** as soon as you have one.
- Never keep the only copy on a single USB stick.



**My product changed — new packaging, new weight. What do I do?**  
**The PID stays the same — it never changes** (invariant I-001). What changes is the version:

- **Physical characteristics changed** (weight, dimensions, GTIN, material) → the same record gets a **new VID**, the version number of the physical data (§12). Previous versions stay on record and remain verifiable.
- **Only text, photos or the suggested price changed** → a new `pip:seq`, same VID.
- **It is a genuinely different product, not a new version of this one** → then you register a separate PID, and the old one can be marked `deprecated` with a pointer to its successor (`pip:successor_pid`, §32).

This is exactly why a PID is compared to a VIN: it outlives every update to the product. If every weight change minted a new number, the identifier would be pointless.

---

### System Questions

**Who governs PIP?**  
The specification is open and governed through a public PRC (Protocol Request for Comments) process — see `GOVERNANCE.md`. Changes happen by consensus. No company can "capture" the protocol — because the mathematical foundation of PIDs is embedded in the specification permanently.

**Does PIP collect my personal data?**  
No. PIP feeds contain only product data. No names, addresses, or personal information. The brand_owner's domain may be public (if you verify your domain for level 2) — but that's your choice.

**Can anyone verify a PID without registration?**  
Yes — and even offline. But it matters what verification actually needs.

**Verification runs against the feed, not against the number alone.** Given a signed feed (a `.json` file), anyone checks four things locally: the PID really derives from the producer's key; the Ed25519 signature is valid; `feed_hash` matches; the version chain is unbroken. No server, no registration — the tools live in `reference/` and `scripts/`.

**The 16-character PID on its own is not enough** — that is a property of cryptography, not a gap. A PID is a hash, and a key cannot be recovered from a hash. You need either the feed itself or the `pubkey` + `nonce` pair. So:

- You have a **link to the feed** (e.g. from a QR code on the box) → you verify it yourself, needing nobody. ✅
- You have **only the bare number** → you first need to learn where the feed lives. That is what an index is for — and that is Phase 2.

*(The `GET /p/{PID}` and `GET /verify/{pid}?pubkey=…&nonce=…` endpoints are described in §22 of the specification and belong to Phase 2. Note that `/verify` requires `pubkey` and `nonce` — for the same reason.)*

---

*Питання якого тут немає? Відкрийте GitHub Discussion.*  
*Question not listed here? Open a GitHub Discussion.*
