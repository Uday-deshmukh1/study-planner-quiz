from datetime import datetime, timezone
from validation import text, number, day, rows, require_row
TITLE = 'Study Planner & Quiz'

def initialize(db):
    db.execute('CREATE TABLE IF NOT EXISTS sessions(id INTEGER PRIMARY KEY,topic TEXT NOT NULL,scheduled TEXT NOT NULL,minutes INTEGER NOT NULL,done INTEGER NOT NULL DEFAULT 0)')
    db.execute('CREATE TABLE IF NOT EXISTS questions(id INTEGER PRIMARY KEY,subject TEXT NOT NULL,prompt TEXT NOT NULL,a TEXT NOT NULL,b TEXT NOT NULL,c TEXT NOT NULL,d TEXT NOT NULL,correct TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY,question_id INTEGER NOT NULL REFERENCES questions(id),choice TEXT NOT NULL,correct INTEGER NOT NULL,created_at TEXT NOT NULL)')

def state(db):
    return {'sessions': rows(db, 'SELECT * FROM sessions ORDER BY scheduled,id'), 'questions': rows(db, 'SELECT id,subject,prompt,a,b,c,d FROM questions ORDER BY id'), 'attempts': rows(db, 'SELECT attempts.*,questions.subject,questions.prompt FROM attempts JOIN questions ON question_id=questions.id ORDER BY attempts.id DESC')}

def choice(data, name):
    value = text(data, name).upper()
    if value not in ('A', 'B', 'C', 'D'):
        raise ValueError('Choose A, B, C or D.')
    return value

def action(db, data):
    action = text(data, 'action')
    if action == 'session':
        values = (text(data, 'topic'), day(data, 'scheduled'), number(data, 'minutes', 5, 480))
        db.execute('INSERT INTO sessions(topic,scheduled,minutes) VALUES(?,?,?)', values)
    elif action == 'toggle':
        identifier = number(data, 'id')
        require_row(db, 'sessions', identifier)
        db.execute('UPDATE sessions SET done=1-done WHERE id=?', (identifier,))
    elif action == 'question':
        values = tuple((text(data, key, 1000) for key in ('subject', 'prompt', 'a', 'b', 'c', 'd'))) + (choice(data, 'correct'),)
        db.execute('INSERT INTO questions(subject,prompt,a,b,c,d,correct) VALUES(?,?,?,?,?,?,?)', values)
    elif action == 'answer':
        identifier, answer = (number(data, 'id'), choice(data, 'choice'))
        q = require_row(db, 'questions', identifier)
        correct = answer == q['correct']
        db.execute('INSERT INTO attempts(question_id,choice,correct,created_at) VALUES(?,?,?,?)', (identifier, answer, int(correct), datetime.now(timezone.utc).isoformat(timespec='seconds')))
        return {'correct': correct, 'answer': q['correct'], 'explanation': q[q['correct'].lower()]}
    else:
        raise ValueError('Unknown action.')
    return {'message': 'Saved.'}
