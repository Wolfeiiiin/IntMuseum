#!/usr/bin/env python3
"""Safe content manager for Internet Museum GitHub Actions admin workflow."""
import json, os, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = {
    'quiz': ROOT / 'quiz-questions.json',
    'game': ROOT / 'data' / 'games.json',
    'event': ROOT / 'data' / 'games-events.json',
}

def load(path):
    if not path.exists(): return []
    with path.open(encoding='utf-8') as f: data = json.load(f)
    if not isinstance(data, list): raise ValueError(f'{path.name}: ожидается JSON-массив')
    return data

def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    tmp.replace(path)

def validate(kind, item):
    if not isinstance(item, dict): raise ValueError('record_json должен содержать JSON-объект')
    required = {
        'quiz': ['id','category','question','options','answer','explanation'],
        'game': ['id','title','year','developer','description'],
        'event': ['id','year','title','description'],
    }[kind]
    missing = [k for k in required if k not in item or item[k] in ('', None)]
    if missing: raise ValueError('Не заполнены обязательные поля: ' + ', '.join(missing))
    if kind == 'quiz':
        if not isinstance(item['options'], list) or len(item['options']) < 2:
            raise ValueError('У вопроса options должен быть массив минимум из двух вариантов')
        if item['answer'] not in item['options']:
            raise ValueError('Правильный ответ answer должен совпадать с одним из options')
        if len(set(item['options'])) != len(item['options']):
            raise ValueError('Варианты ответа не должны повторяться')
    if kind in ('game','event'):
        try: item['year'] = int(item['year'])
        except Exception: raise ValueError('Поле year должно быть числом')
    return item

def main():
    operation = os.environ.get('OPERATION', '').strip()
    record_raw = os.environ.get('RECORD_JSON', '').strip()
    record_id = os.environ.get('RECORD_ID', '').strip()
    mapping = {
      'add_quiz': ('quiz','add'), 'update_quiz': ('quiz','update'), 'delete_quiz': ('quiz','delete'),
      'add_game': ('game','add'), 'update_game': ('game','update'), 'delete_game': ('game','delete'),
      'add_event': ('event','add'), 'update_event': ('event','update'), 'delete_event': ('event','delete'),
    }
    if operation not in mapping: raise ValueError('Неизвестная операция')
    kind, action = mapping[operation]; path = FILES[kind]; items = load(path)
    if action == 'delete':
        if not record_id: raise ValueError('Для удаления укажи record_id')
        new = [x for x in items if str(x.get('id','')) != record_id]
        if len(new) == len(items): raise ValueError(f'Запись с id={record_id} не найдена')
        items = new
        print(f'Удалена запись {record_id}')
    else:
        if not record_raw: raise ValueError('Добавь JSON записи в record_json')
        try: item = json.loads(record_raw)
        except json.JSONDecodeError as e: raise ValueError(f'Ошибка JSON: {e}')
        item = validate(kind, item)
        idx = next((i for i,x in enumerate(items) if str(x.get('id','')) == str(item['id'])), None)
        if action == 'add':
            if idx is not None: raise ValueError(f"ID {item['id']} уже существует. Для изменения выбери update.")
            items.append(item); print(f"Добавлена запись {item['id']}")
        else:
            if idx is None: raise ValueError(f"Запись с id={item['id']} не найдена")
            items[idx] = item; print(f"Обновлена запись {item['id']}")
    save(path, items)
    print(f'Файл обновлён: {path.relative_to(ROOT)}; всего записей: {len(items)}')

if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print(f'ОШИБКА: {exc}', file=sys.stderr); sys.exit(1)
