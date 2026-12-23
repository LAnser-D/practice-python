"""Частотный словарь для текста в UTF-8."""
import argparse
from collections import Counter
import re
from student import ROOT


def frequencies(text):
    counts = Counter(re.findall(r'[^\W\d_]+', text.casefold()))
    return ''.join(f'{word} {count}\n' for word, count in
                   sorted(counts.items(), key=lambda item: (-item[1], item[0])))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('-с', '-c', dest='console', action='store_true')
    args = parser.parse_args()
    try:
        output = frequencies((ROOT / 'resourse_1.txt').read_text(encoding='utf-8-sig'))
        if args.console:
            print(output, end='')
        else:
            (ROOT / 'result_1.txt').write_text(output, encoding='utf-8')
    except (OSError, UnicodeError) as error:
        parser.exit(1, f'Ошибка работы с файлом: {error}\n')


if __name__ == '__main__':
    main()

