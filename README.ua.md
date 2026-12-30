<div align="center">

# Vibecoding RPC

Статус у Discord, який показує, що саме зараз робить Claude Code. З анімованим піксельним маскотом.

<a href="README.md">English</a> · <a href="README.ru.md">Русский</a> · <b>Українська</b>

<img src="docs/preview-ua.gif" width="540" alt="Vibecoding RPC">

</div>

## Що вміє

- **Живі дані.** Поточна дія, модель, токени за сьогодні та кількість правок у файлах.
- **Усі локальні чати одразу.** Рахує всі сесії Claude Code на цьому комп’ютері, нові підхоплює сам.
- **Три мови.** Англійська, російська та українська, перемикаються без перезапуску.
- **Завжди в профілі.** Через 5 хвилин тиші маскот засинає, а таймер показує, скільки він спить. Повернешся, і він прокинеться.
- **Приватно.** Назви проєктів, файли та текст листування в Discord не потрапляють.

## Маскот

| Анімація | Коли |
|:---:|---|
| <img src="art/typing.gif" width="96" alt=""> | Пише код або ганяє команди |
| <img src="art/reading.gif" width="96" alt=""> | Читає код або гуглить |
| <img src="art/thinking.gif" width="96" alt=""> | Думає або роздає задачі агентам |
| <img src="art/waiting.gif" width="96" alt=""> | Чекає на твій промпт |
| <img src="art/sleeping.gif" width="96" alt=""> | У тебе перерва |

## Встановлення

### Просто

1. Завантаж **[VibecodingRPC.exe](https://github.com/kernelfoxx/vibecoding-rpc-art/releases/latest/download/VibecodingRPC.exe)**.
2. Поклади в теку, де він лежатиме постійно, і відкрий, коли Discord запущено. Python не потрібен.
3. Біля годинника з’явиться іконка з маскотом (може сховатися за стрілкою **^**). Натисни на неї, щоб змінити мову, увімкнути автозапуск або вийти.

Windows може написати, що захистила ваш комп’ютер, бо файл не має платного підпису. Якщо довіряєш проєкту, натисни **Докладніше → Усе одно запустити**. Файл збирає з цього коду [GitHub Actions](https://github.com/kernelfoxx/vibecoding-rpc-art/actions), а його SHA-256 є на [сторінці релізу](https://github.com/kernelfoxx/vibecoding-rpc-art/releases/latest).

### З вихідного коду

Потрібні Windows, [Python 3.9+](https://www.python.org/downloads/) (в інсталяторі постав галочку **Add python.exe to PATH**), [Git](https://git-scm.com/downloads), застосунок Discord і Claude Code.

```powershell
git clone https://github.com/kernelfoxx/vibecoding-rpc-art.git
cd vibecoding-rpc-art
python -m pip install -r requirements.txt
python main.py
```

**Application ID уже вписано в код**, створювати в Discord нічого не треба: завантажив, запустив, працює. Це публічний ID, а не пароль, доступу до чийогось акаунта він не дає.

Discord має бути відкритий. Якщо в консолі з’явилося `Connected to Discord`, усе працює. Зупинити: Ctrl+C.

## Мова

Натисни на іконку біля годинника й вибери мову. Якщо запускаєш із вихідного коду, можна й так:

```powershell
python main.py --lang en
python main.py --lang ru
python main.py --lang ua
```

Вибір запам’ятовується. Якщо статус уже запущено, він перемкнеться протягом 15 секунд.

## Автозапуск із Windows

Вмикається в меню іконки біля годинника. Якщо запускаєш із вихідного коду, те саме робить цей скрипт, і він одразу запускає статус без вікна консолі:

```powershell
powershell -ExecutionPolicy Bypass -File autostart.ps1
```

Прибрати з автозавантаження:

```powershell
powershell -ExecutionPolicy Bypass -File autostart.ps1 -Remove
```

Після цього не перенось теку. Якщо переніс, запусти першу команду ще раз.

## Налаштування під себе

- **Своя назва в шапці (за бажанням).** Із вбудованим ID там «Vibecoding». Щоб змінити, створи застосунок на [Discord Developer Portal](https://discord.com/developers/applications): його назва буде після «Грає в». Впиши його Application ID у `CLIENT_ID` в `main.py`.
- **Тексти.** Змінюються в `TEXTS` у `main.py`.
- **Маскот.** Зміни `make_art.py`, потім виконай `pip install pillow` і `python make_art.py`. Виклади гіфки у відкритий доступ і впиши адресу теки в `ART_BASE`: з твого диска Discord картинки не завантажить.

## Якщо щось не так

**Статусу немає в профілі**<br>
У налаштуваннях Discord знайди розділ приватності активності та дозволь нею ділитися. Ще перевір, що в тебе не стоїть «Невидимий».

**`Discord is unavailable`**<br>
Відкрий застосунок Discord. Версія в браузері не підходить. Скрипт перепід’єднається сам.

**`Already running`**<br>
Одна копія вже працює, друга не потрібна.

**Картинка не рухається**<br>
Наведи на неї мишку.

**Не видно хмарних сесій**<br>
Їхніх логів немає на твоєму комп’ютері, тому скрипт їх не бачить. З чатами на claude.ai те саме.

**Запустився з Windows, але мовчить**<br>
Зазирни в `rpc.log` поруч із `main.py`. Якщо в тебе `.exe`, він лежить у `%LOCALAPPDATA%\VibecodingRPC`.

## Як це працює

Claude Code зберігає логи сесій у `~/.claude/projects`. Раз на 15 секунд скрипт дочитує нові рядки й надсилає в Discord лише тип дії, модель, лічильники та час початку сесії.

---

Неофіційний фанатський проєкт. Не пов’язаний з Anthropic і Discord.

Ліцензія: [MIT](LICENSE).
