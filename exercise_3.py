"""Обычный и инженерный калькулятор для варианта Л."""
import ast
import math
import operator
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from student import ROOT, student_id

BINARY = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
          ast.Div: operator.truediv, ast.Pow: math.pow}
FUNCTIONS = {'sqrt': math.sqrt, 'cube': lambda value: value ** 3,
             'asin': math.asin, 'acos': math.acos}


def settings(identifier):
    def reduce_digits(digits, limit):
        total = sum(map(int, digits))
        while total > limit:
            total = sum(map(int, str(total)))
        return total

    return 2 + reduce_digits(identifier, 10), max(2, reduce_digits(identifier[-3:], 9))


def evaluate(expression):
    expression = expression.strip().replace(',', '.').replace('^', '**')
    if len(expression) > 400:
        raise ValueError('Слишком длинное выражение')

    def visit(node):
        match node:
            case ast.Constant(value=value) if type(value) in (int, float):
                return float(value)
            case ast.UnaryOp(op=ast.UAdd() | ast.USub(), operand=operand):
                value = visit(operand)
                return -value if isinstance(node.op, ast.USub) else value
            case ast.BinOp(left=left, op=op, right=right) if type(op) in BINARY:
                return BINARY[type(op)](visit(left), visit(right))
            case ast.Call(func=ast.Name(id=name), args=[argument], keywords=[]) if name in FUNCTIONS:
                return FUNCTIONS[name](visit(argument))
            case _:
                raise ValueError('Недопустимое выражение')

    value = visit(ast.parse(expression, mode='eval').body)
    if not math.isfinite(value):
        raise ValueError('Число вне допустимого диапазона')
    return value


class Calculator:
    def __init__(self, window, identifier):
        lines, cells = settings(identifier)
        self.window = window
        self.memory = [0.0] * cells
        self.slot = tk.StringVar(value='1')
        self.expression = tk.StringVar()
        self.status = tk.StringVar()
        self.expanded = False
        window.title('Калькулятор')
        main = ttk.Frame(window, padding=12)
        main.grid(sticky='nsew')
        entry = ttk.Entry(main, textvariable=self.expression, justify='right', width=28, font=('Segoe UI', 16))
        entry.grid(columnspan=4, sticky='ew', pady=(0, 4))
        ttk.Label(main, textvariable=self.status, foreground='#a12624').grid(row=1, columnspan=4, sticky='w')
        rows = [('MC', 'MR', 'MS', 'M+'), ('M−', 'C', '(', ')'),
                ('7', '8', '9', '/'), ('4', '5', '6', '*'), ('1', '2', '3', '-'),
                ('±', '0', '.', '+'), ('√', '^', '=', 'Инж.')]
        actions = {'=': self.equals, 'C': self.clear, '±': self.negate, '√': lambda: self.wrap('sqrt'),
                   'Инж.': self.toggle}
        for index, row in enumerate(rows, start=2):
            for column, label in enumerate(row):
                if label.startswith('M'):
                    command = lambda name=label: self.use_memory(name)
                else:
                    command = actions.get(label, lambda token=label: self.insert(token))
                ttk.Button(main, text=label, command=command).grid(
                    row=index, column=column, sticky='ew', padx=2, pady=2)
        self.panel = ttk.Frame(window, padding=(0, 12, 12, 12))
        ttk.Label(self.panel, text='История вычислений').pack(anchor='w')
        self.history = ScrolledText(self.panel, height=lines, width=41, state='disabled')
        self.history.pack(fill='both', pady=(3, 8))
        functions = ttk.Frame(self.panel)
        functions.pack(fill='x')
        for label, name in [('x³', 'cube'), ('asin', 'asin'), ('acos', 'acos')]:
            ttk.Button(functions, text=label, command=lambda f=name: self.wrap(f)).pack(side='left')
        ttk.Label(self.panel, text='Ячейка памяти').pack(side='left', pady=(6, 0))
        ttk.Combobox(self.panel, state='readonly', width=4, textvariable=self.slot,
                     values=tuple(map(str, range(1, cells + 1)))).pack(side='left', padx=5, pady=(6, 0))
        window.bind('<Return>', lambda event: self.equals())
        window.bind('<Escape>', lambda event: self.clear())
        entry.focus_set()

    def insert(self, token):
        self.status.set('')
        self.expression.set(self.expression.get() + token)

    def clear(self):
        self.expression.set('')
        self.status.set('')

    def negate(self):
        text = self.expression.get().strip()
        if text and text[-1] not in '+-*/^(':
            self.expression.set(f'-({text})')
        else:
            self.insert('-')

    def wrap(self, name):
        text = self.expression.get().strip()
        if text:
            self.expression.set(f'{name}({text})')
            self.equals()
        else:
            self.insert(name + '(')

    def equals(self):
        text = self.expression.get()
        try:
            result = repr(evaluate(text))
        except ZeroDivisionError:
            self.status.set('Ошибка: деление на ноль')
        except (SyntaxError, ValueError, OverflowError):
            self.status.set('Ошибка: проверьте выражение и область определения')
        else:
            if result.endswith('.0'):
                result = result[:-2]
            self.expression.set(result)
            self.status.set('')
            line = f'{text} = {result}\n'
            self.history.configure(state='normal')
            self.history.insert('end', line)
            self.history.see('end')
            self.history.configure(state='disabled')
            try:
                with (ROOT / 'result_3.txt').open('a', encoding='utf-8') as stream:
                    stream.write(line)
            except OSError as error:
                self.status.set(f'Ошибка записи истории: {error}')

    def use_memory(self, command):
        index = int(self.slot.get()) - 1 if self.expanded else 0
        if command == 'MR':
            self.expression.set(repr(self.memory[index]))
        elif command == 'MC':
            self.memory[index] = 0
        else:
            try:
                value = evaluate(self.expression.get())
                updated = {'MS': value, 'M+': self.memory[index] + value,
                           'M−': self.memory[index] - value}[command]
                if not math.isfinite(updated):
                    raise ValueError('Переполнение памяти')
                self.memory[index] = updated
            except (SyntaxError, ValueError, ArithmeticError):
                self.status.set('Ошибка: введите допустимое число для памяти')
                return
        self.status.set('')

    def toggle(self):
        self.expanded = not self.expanded
        if self.expanded:
            self.panel.grid(row=0, column=1, sticky='nsew')
        else:
            self.panel.grid_remove()


def main():
    identifier = student_id()
    window = tk.Tk()
    Calculator(window, identifier)
    window.mainloop()


if __name__ == '__main__':
    main()

