ПАТЧИ ДЛЯ upstream: IvanSkainet/arena-agent (база: master 6ac86ae8)

Папки:
  ready/            — 8 патчей, можно отправлять
  ready/pr-bodies/  — текст PR для каждого патча (первая строка = заголовок)
  owner-decision/   — патч 09, НЕ отправлять без решения владельца
  README.md         — подробная инструкция

ПОРЯДОК (для каждого патча — своя ветка):
1. Сделать fork IvanSkainet/arena-agent в свой аккаунт (кнопка Fork на GitHub).
2. git clone https://github.com/<ВАШ_ЛОГИН>/arena-agent.git && cd arena-agent
3. git remote add upstream https://github.com/IvanSkainet/arena-agent.git
   git fetch upstream
4. git checkout -b fix/<имя> upstream/master
5. git am --3way /путь/к/ready/<патч>.patch
6. pip install -e ".[full,dev]" && pytest <тест из патча> -q
7. git push -u origin fix/<имя>
8. gh pr create -R IvanSkainet/arena-agent --base master \
      --head <ВАШ_ЛОГИН>:fix/<имя> \
      --title "<первая строка из pr-bodies/...md>" \
      --body-file /путь/к/ready/pr-bodies/<...>.md
   (базовая ветка upstream — master, не main)

Порядок патчей не важен: каждый применяется к master отдельно.
Проверено: все 8 подряд — 6062 passed, 0 падений.
