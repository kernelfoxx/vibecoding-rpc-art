<div align="center">

# Vibecoding RPC

Статус в Discord, который показывает, что прямо сейчас делает Claude Code. С анимированным пиксельным маскотом.

<a href="README.md">English</a> · <b>Русский</b> · <a href="README.ua.md">Українська</a>

<img src="docs/preview-ru.gif" width="540" alt="Vibecoding RPC">

</div>

## Что умеет

- **Живые данные.** Текущее действие, модель, токены за сегодня и число правок в файлах.
- **Все локальные чаты сразу.** Считает все сессии Claude Code на этом компьютере, новые подхватывает сам.
- **Три языка.** Английский, русский и украинский, переключаются без перезапуска.
- **Всегда в профиле.** Через 5 минут тишины маскот засыпает, а таймер показывает, сколько он спит. Вернёшься, и он проснётся.
- **Приватно.** Названия проектов, файлы и текст переписки в Discord не попадают.

## Маскот

| Анимация | Когда |
|:---:|---|
| <img src="art/typing.gif" width="96" alt=""> | Пишет код или гоняет команды |
| <img src="art/reading.gif" width="96" alt=""> | Читает код или гуглит |
| <img src="art/thinking.gif" width="96" alt=""> | Думает или раздаёт задачи агентам |
| <img src="art/waiting.gif" width="96" alt=""> | Ждёт твой промпт |
| <img src="art/sleeping.gif" width="96" alt=""> | У тебя перерыв |

## Установка

### Просто

1. Скачай **[VibecodingRPC.exe](https://github.com/kernelfoxx/vibecoding-rpc-art/releases/latest/download/VibecodingRPC.exe)**.
2. Положи в папку, где он будет лежать постоянно, и открой при запущенном Discord. Python не нужен.
3. Возле часов появится иконка с маскотом (может спрятаться за стрелкой **^**). Нажми на неё, чтобы сменить язык, включить автозапуск или выйти.

Windows может написать «Система Windows защитила ваш компьютер», потому что у файла нет платной подписи. Если доверяешь проекту, нажми **Подробнее → Выполнить в любом случае**. Файл собирает из этого кода [GitHub Actions](https://github.com/kernelfoxx/vibecoding-rpc-art/actions), а его SHA-256 есть на [странице релиза](https://github.com/kernelfoxx/vibecoding-rpc-art/releases/latest).

### Из исходников

Нужны Windows, [Python 3.9+](https://www.python.org/downloads/) (в установщике поставь галочку **Add python.exe to PATH**), [Git](https://git-scm.com/downloads), приложение Discord и Claude Code.

```powershell
git clone https://github.com/kernelfoxx/vibecoding-rpc-art.git
cd vibecoding-rpc-art
python -m pip install -r requirements.txt
python main.py
```

**Application ID уже вписан в код**, создавать в Discord ничего не нужно: скачал, запустил, работает. Это публичный ID, а не пароль, доступа к чьему-либо аккаунту он не даёт.

Discord должен быть открыт. Если в консоли появилось `Connected to Discord`, всё работает. Остановить: Ctrl+C.

## Язык

Нажми на иконку возле часов и выбери язык. Если запускаешь из исходников, можно и так:

```powershell
python main.py --lang en
python main.py --lang ru
python main.py --lang ua
```

Выбор запоминается. Если статус уже запущен, он переключится в течение 15 секунд.

## Автозапуск с Windows

Включается в меню иконки возле часов. Если запускаешь из исходников, то же самое делает этот скрипт, и он сразу запускает статус без окна консоли:

```powershell
powershell -ExecutionPolicy Bypass -File autostart.ps1
```

Убрать из автозагрузки:

```powershell
powershell -ExecutionPolicy Bypass -File autostart.ps1 -Remove
```

После этого не переноси папку. Если перенёс, запусти первую команду ещё раз.

## Настройка под себя

- **Своё название в шапке (по желанию).** Со встроенным ID там «Vibecoding». Чтобы поменять, создай приложение на [Discord Developer Portal](https://discord.com/developers/applications): его имя будет после «Играет в». Впиши его Application ID в `CLIENT_ID` в `main.py`.
- **Тексты.** Меняются в `TEXTS` в `main.py`.
- **Маскот.** Поправь `make_art.py`, затем выполни `pip install pillow` и `python make_art.py`. Выложи гифки в открытый доступ и впиши адрес папки в `ART_BASE`: с твоего диска Discord картинки не загрузит.

## Если что-то не так

**Статуса нет в профиле**<br>
В настройках Discord найди раздел приватности активности и разреши ею делиться. Ещё проверь, что у тебя не стоит «Невидимый».

**`Discord is unavailable`**<br>
Открой приложение Discord. Версия в браузере не подходит. Скрипт переподключится сам.

**`Already running`**<br>
Одна копия уже работает, вторая не нужна.

**Картинка не двигается**<br>
Наведи на неё мышку.

**Не видно облачных сессий**<br>
Их логов нет на твоём компьютере, поэтому скрипт их не видит. С чатами на claude.ai то же самое.

**Запустился с Windows, но молчит**<br>
Загляни в `rpc.log` рядом с `main.py`. Если у тебя `.exe`, он лежит в `%LOCALAPPDATA%\VibecodingRPC`.

## Как это работает

Claude Code хранит логи сессий в `~/.claude/projects`. Раз в 15 секунд скрипт дочитывает новые строки и отправляет в Discord только тип действия, модель, счётчики и время начала сессии.

---

Неофициальный фанатский проект. Не связан с Anthropic и Discord.

Лицензия: [MIT](LICENSE).
