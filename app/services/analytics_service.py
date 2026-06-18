import json
from typing import List
from collections import defaultdict
from sqlalchemy.orm import Session

from app.models import Lesson, MockExam, TopicScore


def get_homework_progress(db: Session, student_id: int) -> dict:
    lessons = db.query(Lesson).filter(Lesson.student_id == student_id).all()
    with_hw = [l for l in lessons if l.homework_task or l.homework_description]
    status_counts = defaultdict(int)
    for l in with_hw:
        status_counts[l.homework_status] += 1
    labels = ["Не начато", "Сдано", "Проверено"]
    keys = ["not_started", "submitted", "reviewed"]
    return {
        "labels": labels,
        "values": [status_counts.get(k, 0) for k in keys],
    }


def get_task_scores_chart(db: Session, student_id: int) -> dict:
    scores = (
        db.query(TopicScore)
        .filter(TopicScore.student_id == student_id, TopicScore.task_number.isnot(None))
        .order_by(TopicScore.task_number.asc())
        .all()
    )
    if not scores:
        lessons = (
            db.query(Lesson)
            .filter(
                Lesson.student_id == student_id,
                Lesson.homework_status == "reviewed",
                Lesson.homework_task_scores.isnot(None),
            )
            .all()
        )
        task_map: dict[int, list[float]] = defaultdict(list)
        for lesson in lessons:
            try:
                data = json.loads(lesson.homework_task_scores)
            except (json.JSONDecodeError, TypeError):
                continue
            if not isinstance(data, dict):
                continue
            for key, val in data.items():
                if key.startswith("task_"):
                    try:
                        num = int(key.replace("task_", ""))
                        task_map[num].append(float(val))
                    except ValueError:
                        pass
        categories = [f"№{n}" for n in sorted(task_map.keys())]
        values = [round(sum(v) / len(v), 1) for n, v in sorted(task_map.items())]
        return {"categories": categories, "values": values, "drilldown": {}}

    task_map: dict[int, list[float]] = defaultdict(list)
    for s in scores:
        if s.task_number:
            task_map[s.task_number].append(s.score_percent)
    categories = [f"№{n}" for n in sorted(task_map.keys())]
    values = [round(sum(v) / len(v), 1) for n, v in sorted(task_map.items())]
    return {"categories": categories or ["Нет данных"], "values": values or [0], "drilldown": {}}


def get_mock_exam_dynamics(db: Session, student_id: int) -> dict:
    exams = (
        db.query(MockExam)
        .filter(MockExam.student_id == student_id)
        .order_by(MockExam.date.asc())
        .all()
    )
    return {
        "labels": [e.date.strftime("%d.%m.%Y") for e in exams],
        "scores": [e.score for e in exams],
        "max_scores": [e.max_score for e in exams],
        "titles": [e.title for e in exams],
        "secondary": [e.secondary_score for e in exams],
    }


def get_weak_topics(db: Session, student_id: int) -> List[dict]:
    scores = (
        db.query(TopicScore)
        .filter(TopicScore.student_id == student_id)
        .order_by(TopicScore.recorded_at.desc())
        .all()
    )
    topic_map: dict[str, list[dict]] = defaultdict(list)
    for s in scores:
        label = f"№{s.task_number}" if s.task_number else "Общее"
        topic_map[s.topic].append({"label": label, "percent": round(s.score_percent, 1)})
    result = []
    for topic, items in topic_map.items():
        avg = round(sum(i["percent"] for i in items) / len(items), 1)
        result.append({"topic": topic, "items": items[:5], "average": avg})
    result.sort(key=lambda x: x["average"])
    return result[:10]


def get_student_analytics(db: Session, student_id: int) -> dict:
    return {
        "homework_progress": get_homework_progress(db, student_id),
        "task_scores": get_task_scores_chart(db, student_id),
        "mock_exams": get_mock_exam_dynamics(db, student_id),
        "weak_topics": get_weak_topics(db, student_id),
    }
