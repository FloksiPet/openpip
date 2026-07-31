# PIP Protocol — FAQ

Відповіді на найчастіші запитання. Без технічного жаргону.  
Answers to the most common questions. No technical jargon.

> Детальні технічні пояснення → `spec/v2.2/PIP_Specification_v2_2.md`  
> Простий старт → `README_UA.md` / `README_EN.md`

---

## 🇺🇦 Українська

### Загальні питання

**Що таке PIP і що таке PID?**  
PIP (Product Identity Protocol) — це система. PID (Product Identity number) — це конкретний 10-символьний номер який отримує кожен товар. Як номерний знак на машині — тільки для будь-якого товару у світі.

**Це безкоштовно?**  
Так. Реєстрація PIDs на openpip.org безкоштовна для рівня 1 і 2. Специфікація відкрита. Реалізація відкрита. Система не залежить від жодної компанії.

**Чим PIP відрізняється від штрихкоду або QR-коду?**  
Штрихкод (EAN/GTIN) і QR — це способи зберігати і сканувати числа. Вони нічого не говорять про те чи ці числа справжні і чи відповідають вони конкретному виробнику. PID — це число що математично прив'язане до виробника. Підробити його неможливо. QR-код або штрихкод може містити PID — тоді він стає верифікованим.

**Навіщо мені PIP якщо у мене вже є сторінка на Prom.ua або Rozetka?**  
Ваша сторінка на маркетплейсі — це оренда. Маркетплейс може змінити опис, прибрати фото, або закрити картку. PID — це ваша власність. Навіть якщо Prom.ua зникне завтра, PID вашого товару залишається і всі хто його знає можуть знайти ваші дані.

**Що якщо openpip.org закриється?**  
Система продовжить працювати. PIP децентралізований — будь-хто може запустити власний індекс. Алгоритм PIDs математичний і не залежить від жодного сервера. Це як DNS — якщо один провайдер закривається, інтернет не зупиняється.

**Хто може зареєструвати PID?**  
Будь-хто. Для старту потрібна лише email-адреса (рівень 1). Для розширених можливостей — підтвердження домену (рівень 2) або верифікація компанії через ЄДРПОУ/ГС1 (рівень 3).

---

### Для виробників і продавців

**Скільки часу займає реєстрація?**  
Перший PID — від 5 хвилин. Реєстрація email → заповнення характеристик → публікація. Масова реєстрація (тисячі товарів) — через API або CSV імпорт.

**Хто контролює інформацію про мій товар?**  
Тільки ви. Інформація підписана вашим ключем. Жоден магазин, маркетплейс або навіть openpip.org не може змінити дані підписані вашим ключем. Це як нотаріально завірений документ — підробити неможливо.

**Магазин написав неправильні характеристики мого товару. Що робити?**  
Магазини пишуть власні «лістинги» — ціни і наявність. Але характеристики товару (вага, розміри, матеріал) беруться тільки з вашого підписаного фіду. Якщо магазин показує неправильні характеристики — значить він не підключений до PIP. Ви можете це перевірити.

**Я малий підприємець і не маю сайту. Чи можу я використовувати PIP?**  
Так. Вам не потрібен власний сайт. pform.org (перша PIP-сумісна платформа) дозволяє публікувати фіди без власного хостингу. Для рівня 1 достатньо email.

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

**Що станеться якщо я втрачу свій ключ?**  
Є процедура аварійної ротації ключа (Розділ 30 специфікації) — через підтвердження права власності на домен. Якщо ви втратите і ключ і домен — зв'яжіться з openpip.org адміністрацією для Level 2 процедури. Саме тому рекомендується одразу підтверджувати домен (рівень 2).

**Мій товар змінився — нова упаковка, новий вага. Що робити?**  
Якщо змінились фізичні характеристики — треба реєструвати новий PID. Незмінні характеристики (вага, розміри, матеріал) — це «ДНК» товару. Зміна упаковки без зміни товару — оновлення існуючого PID.

---

### Питання про систему

**Хто управляє PIP?**  
Специфікація відкрита і управляється через публічний PRC (Protocol Request for Comments) процес — дивись `GOVERNANCE.md`. Зміни вносяться консенсусом. Жодна компанія не може «захопити» протокол — бо математична основа PIDs вбудована в специфікацію назавжди.

**Чи збирає PIP мої персональні дані?**  
Ні. PIP фіди містять тільки дані про товари. Ніяких імен, адрес, або особистих даних. Домен brand_owner може бути публічним (якщо ви підтверджуєте домен для рівня 2) — але це ваш вибір.

**Чи можна перевірити будь-який PID без реєстрації?**  
Так. `GET https://openpip.org/p/{PID}` — публічний endpoint без реєстрації. Верифікація `GET /p/{PID}/verify` — також публічна.

---

## 🇬🇧 English

### General Questions

**What are PIP and PID?**  
PIP (Product Identity Protocol) is the system. A PID (Product Identity number) is the specific 16-character number assigned to each product. Think of it like a license plate for a car — but for any product in the world.

**Is this free?**  
Yes. Registering PIDs on openpip.org is free for access levels 1 and 2. The specification is open. The implementation is open. The system doesn't depend on any single company.

**How is PIP different from a barcode or QR code?**  
Barcodes (EAN/GTIN) and QR codes are ways to store and scan numbers. They say nothing about whether those numbers are authentic or tied to a specific manufacturer. A PID is a number mathematically linked to its producer. It can't be faked. A QR code or barcode can contain a PID — then it becomes verifiable.

**Why do I need PIP if I already have a page on Amazon or Etsy?**  
Your marketplace page is rented space. The marketplace can change your description, remove photos, or close your listing. A PID belongs to you. Even if the marketplace disappears tomorrow, your product's PID remains — and anyone who knows it can find your data.

**What if openpip.org shuts down?**  
The system keeps working. PIP is decentralized — anyone can run their own index. The PID algorithm is mathematical and doesn't depend on any server. Like the internet itself — if one provider shuts down, traffic routes around it.

**Who can register a PID?**  
Anyone. To start, all you need is an email address (access level 1). For expanded capabilities — domain verification (level 2) or company verification via GS1/LEI (level 3).

---

### For Manufacturers and Sellers

**How long does registration take?**  
Your first PID — as little as 5 minutes. Register email → fill in product specs → publish. Bulk registration (thousands of products) — via API or CSV import.

**Who controls my product's information?**  
Only you. The data is signed with your key. No store, no marketplace, not even openpip.org can change data signed with your key. It's like a notarized document — impossible to forge.

**A store wrote wrong specs for my product. What can I do?**  
Stores write their own "listings" — prices and availability. But product specifications (weight, dimensions, material) come only from your signed feed. If a store shows wrong specs — they're not connected to PIP. You can verify this.

**I'm a small seller with no website. Can I use PIP?**  
Yes. You don't need your own website. pform.org (the first PIP-compatible platform) lets you publish feeds without your own hosting. For level 1, an email address is enough.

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

**What happens if I lose my key?**  
There's an emergency key rotation procedure (Section 30 of the specification) — through proof of domain ownership. If you lose both the key and the domain — contact openpip.org administration for a Level 2 procedure. This is why domain verification (level 2) is recommended early.

**My product changed — new packaging, new weight. What do I do?**  
If physical specifications changed — register a new PID. Immutable characteristics (weight, dimensions, material) are the product's "DNA." Changing packaging without changing the product — update the existing PID.

---

### System Questions

**Who governs PIP?**  
The specification is open and governed through a public PRC (Protocol Request for Comments) process — see `GOVERNANCE.md`. Changes happen by consensus. No company can "capture" the protocol — because the mathematical foundation of PIDs is embedded in the specification permanently.

**Does PIP collect my personal data?**  
No. PIP feeds contain only product data. No names, addresses, or personal information. The brand_owner's domain may be public (if you verify your domain for level 2) — but that's your choice.

**Can anyone verify a PID without registration?**  
Yes. `GET https://openpip.org/p/{PID}` is a public endpoint requiring no registration. Verification `GET /p/{PID}/verify` is also public.

---

*Питання якого тут немає? Відкрийте GitHub Discussion.*  
*Question not listed here? Open a GitHub Discussion.*
