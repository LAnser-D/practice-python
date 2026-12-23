"""Учебная система обработки банковских команд."""
from fractions import Fraction
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox
from tkinter.scrolledtext import ScrolledText
from student import ROOT, student_id


class Bank:
    def __init__(self, balance):
        self.accounts = {'Lansere': balance}

    def balances(self, names):
        return [f'{name} {self.accounts[name]}' for name in names]

    def change(self, name, amount):
        self.accounts[name] = self.accounts.get(name, 0) + amount

    def execute(self, line):
        match line.split():
            case ['BALANCE']:
                return self.balances(self.accounts)
            case ['BALANCE', name]:
                return self.balances([name]) if name in self.accounts else ['NO CLIENT']
            case ['DEPOSIT' | 'WITHDRAW' as command, name, value]:
                amount = int(value)
                if amount < 0:
                    raise ValueError('Отрицательная сумма')
                self.change(name, amount if command == 'DEPOSIT' else -amount)
                return self.balances([name])
            case ['TRANSFER', source, target, value]:
                amount = int(value)
                if amount < 0:
                    raise ValueError('Отрицательная сумма')
                self.change(source, -amount)
                self.change(target, amount)
                return self.balances(dict.fromkeys((source, target)))
            case ['INCOME', value]:
                rate = Fraction(value) / 100
                if rate < 0:
                    raise ValueError('Отрицательная ставка')
                for name, balance in self.accounts.items():
                    if balance > 0:
                        self.accounts[name] = int(balance * (1 + rate))
                return self.balances(self.accounts)
            case _:
                raise ValueError('Неизвестная команда')

    def run(self, text):
        blocks = []
        for number, line in enumerate((row.strip() for row in text.splitlines() if row.strip()), 1):
            if number > 20:
                blocks.append('ОШИБКА: допускается не более 20 команд за расчёт\n')
                break
            try:
                result = self.execute(line)
            except (ValueError, ZeroDivisionError):
                blocks.append(f'ОШИБКА: {line}\n')
                break
            blocks.append(line + '\n' + ''.join(f'    {row}\n' for row in result) + '>>>\n')
        return ''.join(blocks)


def main():
    bank = Bank(int(student_id()))
    window = tk.Tk()
    window.title('Управление счетами клиентов')
    window.minsize(560, 430)
    window.columnconfigure(0, weight=1)
    window.rowconfigure(1, weight=1)
    window.rowconfigure(4, weight=1)
    ttk.Label(window, text='Команды, по одной на строку').grid(sticky='w', padx=12)
    commands = ScrolledText(window, height=9, undo=True)
    commands.grid(row=1, sticky='nsew', padx=12, pady=4)
    controls = ttk.Frame(window)
    controls.grid(row=2, sticky='ew', padx=12, pady=4)
    filename = ttk.Entry(controls, width=28)
    filename.insert(0, 'resourse_2.txt')
    ttk.Label(window, text='Результаты').grid(row=3, sticky='w', padx=12)
    output = ScrolledText(window, height=10, state='disabled')
    output.grid(row=4, sticky='nsew', padx=12, pady=4)

    def calculate(event=None):
        result = bank.run(commands.get('1.0', 'end-1c'))
        output.configure(state='normal')
        output.delete('1.0', 'end')
        output.insert('1.0', result)
        output.configure(state='disabled')
        try:
            (ROOT / 'result_2.txt').write_text(result, encoding='utf-8')
        except OSError as error:
            messagebox.showerror('Сохранение результата', str(error))
        return 'break'

    def load(event=None):
        try:
            path = Path(filename.get().strip())
            text = (ROOT / path).read_text(encoding='utf-8-sig')
        except (OSError, UnicodeError) as error:
            messagebox.showerror('Загрузка команд', str(error))
            return 'break'
        commands.delete('1.0', 'end')
        commands.insert('1.0', text)
        commands.focus_set()
        return 'break'

    ttk.Button(controls, text='Расчёт / Calculate', command=calculate).pack(side='left')
    ttk.Label(controls, text=' Файл ').pack(side='left')
    filename.pack(side='left', fill='x', expand=True)
    ttk.Button(controls, text='Загрузить', command=load).pack(side='left', padx=6)
    ttk.Label(window, text='Enter — расчёт, Ctrl+Enter — новая строка, Shift+Enter — загрузка').grid(
        row=5, sticky='w', padx=12, pady=7)
    window.bind('<Return>', calculate)
    window.bind('<Shift-Return>', load)

    def newline(event):
        commands.insert('insert', '\n')
        return 'break'

    commands.bind('<Return>', calculate)
    commands.bind('<Shift-Return>', load)
    commands.bind('<Control-Return>', newline)
    commands.focus_set()
    window.mainloop()


if __name__ == '__main__':
    main()

