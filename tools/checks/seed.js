(() => {
  const now = Date.now(), iso = d => new Date(d).toISOString(), day = 864e5;
  const subjects = [], topics = [], log = [], todos = [], events = [], dumps = [];
  const names = ['Pharmacology', 'Physiology', 'Regional', 'Obstetric', 'Cardiac', 'ICU'];
  names.forEach((n, i) => subjects.push({ id: 's' + i, name: n, created: iso(now - 90 * day) }));
  for (let i = 0; i < 80; i++) topics.push({ id: 't' + i, subjectId: 's' + (i % 6), name: names[i % 6] + ' topic ' + i, pointer: '', link: i % 3 ? 'goodnotes://x' + i : 'https://www.bjaed.org/x' + i, pagesTotal: 20, created: iso(now - 80 * day) });
  for (let i = 0; i < 900; i++) log.push({ id: 'l' + i, topicId: 't' + (i % 80), date: iso(now - (i % 70) * day - (i % 13) * 36e5), note: i % 5 ? '' : 'note ' + i, mins: 20 + (i % 40), page: i % 20 });
  for (let i = 0; i < 40; i++) todos.push({ id: 'd' + i, text: 'Todo ' + i, done: i % 3 === 0, created: iso(now - i * day), doneAt: i % 3 === 0 ? iso(now - i * day / 2) : null });
  for (let i = 0; i < 25; i++) events.push({ id: 'e' + i, title: 'Event ' + i, date: new Date(now + (i - 5) * day).toISOString().slice(0, 10), created: iso(now) });
  for (let i = 0; i < 30; i++) dumps.push({ id: 'b' + i, text: i % 4 ? 'idea ' + i : 'buy batteries ' + i, created: iso(now - i * day) });
  const s = { version: 2, subjects, topics, log, todos, events, dumps, settings: { myName: 'Apoorva' }, meta: { created: iso(now - 100 * day) } };
  localStorage.setItem('studydesk.v1', JSON.stringify(s));
})();
