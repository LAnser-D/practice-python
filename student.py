"""Общие параметры индивидуального варианта."""
import argparse
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def student_id():
    parser = argparse.ArgumentParser()
    default = ROOT / 'student_id.txt'
    parser.add_argument('student_id', nargs='?', default=(
        default.read_text(encoding='utf-8-sig').strip() if default.exists() else None))
    args = parser.parse_args()
    if args.student_id is None or not re.fullmatch(r'[0-9]{8}', args.student_id):
        parser.error('Укажите восьмизначный ID студента аргументом или в student_id.txt')
    return args.student_id

