"""Визуализация направленных Ханойских башен на восьми шпинделях."""
from array import array
from collections import deque
from dataclasses import dataclass
from fractions import Fraction
from functools import lru_cache
from heapq import heappop, heappush
import random
import tkinter as tk
from tkinter import ttk
from student import student_id

EDGES = {1: (2, 3), 8: (7, 6)}
EDGES.update({peg: (peg - 1, peg + 1) for peg in range(2, 8)})


def initial_positions(identifier):
    return {10 * peg + rank: peg
            for peg, count in zip(range(8, 0, -1), map(int, identifier))
            for rank in range(1, count + 1)}


@dataclass(frozen=True)
class Transfer:
    pegs: tuple
    count: int
    source: int
    target: int


@lru_cache(maxsize=None)
def transfer_plan(transfer):
    """Кратчайшая перекладка целой стопки в пределах трёх шпинделей."""
    pegs, count, source, target = (
        transfer.pegs, transfer.count, transfer.source, transfer.target)
    if count == 0 or source == target:
        return 0, ()
    if count == 1 and target in EDGES[source]:
        return 1, ()
    if len(pegs) > 3:
        return interval_plan(pegs, count)[source, target]
    start = (source, source)
    goal = (target, target)
    distances = {start: 0}
    queue = [(0, start, ())]
    while queue:
        distance, state, path = heappop(queue)
        if distance != distances[state]:
            continue
        if state == goal:
            return distance, path
        big, small = state
        options = []
        for peg in pegs:
            if peg != small:
                block = Transfer(pegs, count - 1, small, peg)
                options.append(((big, peg), block, transfer_plan(block)[0], 0))
            if peg in EDGES[big] and (count == 1 or small not in (big, peg)):
                options.append(((peg, small), Transfer(pegs, 1, big, peg), 1, count - 1))
        for next_state, block, cost, offset in options:
            next_distance = distance + cost
            if next_distance < distances.get(next_state, float('inf')):
                distances[next_state] = next_distance
                heappush(queue, (next_distance, next_state, path + ((block, cost, offset),)))
    raise RuntimeError('Шпиндели не связаны')


@lru_cache(maxsize=None)
def interval_plan(pegs, count):
    """Выбирает самый короткий маршрут среди рассматриваемых разбиений стопки."""
    plans = {}
    for source in pegs:
        for target in pegs:
            if source == target:
                plans[source, target] = 0, ()
                continue
            best = float('inf'), ()
            if count == 1 and target in EDGES[source]:
                plans[source, target] = 1, ((Transfer(pegs, 1, source, target), 1, 0),)
                continue
            for parking in (pegs[0], pegs[-1]):
                if parking in (source, target):
                    continue
                remaining = tuple(peg for peg in pegs if peg != parking)
                for parked in range(count):
                    first = Transfer(pegs, parked, source, parking)
                    middle = Transfer(remaining, count - parked, source, target)
                    last = Transfer(pegs, parked, parking, target)
                    lengths = tuple(transfer_plan(block)[0] for block in (first, middle, last))
                    if sum(lengths) < best[0]:
                        best = sum(lengths), tuple(
                            (block, length, offset)
                            for block, length, offset in zip(
                                (first, middle, last), lengths, (0, parked, 0))
                            if length)
            plans[source, target] = best
    # Разрешаем перекладывать собранную стопку через промежуточный шпиндель.
    for via in pegs:
        for source in pegs:
            for target in pegs:
                left, right = plans[source, via], plans[via, target]
                if left[0] + right[0] < plans[source, target][0]:
                    plans[source, target] = left[0] + right[0], left[1] + right[1]
    return plans


REVERSE_EDGES = {peg: tuple(source for source in EDGES if peg in EDGES[source])
                 for peg in EDGES}


@lru_cache(maxsize=6)
def projected_distances(size):
    """Расстояния до цели по направленному графу с выбранными дисками."""
    distance = array('i', [-1]) * (8 ** size)
    distance[0] = 0
    queue = deque([0])
    shifts = tuple(3 * index for index in range(size))
    while queue:
        state = queue.popleft()
        top = [size] * 8
        for index, shift in enumerate(shifts):
            peg = (state >> shift) & 7
            if top[peg] == size:
                top[peg] = index
        next_distance = distance[state] + 1
        for peg, index in enumerate(top):
            if index == size:
                continue
            for source in REVERSE_EDGES[peg + 1]:
                predecessor = source - 1
                if top[predecessor] < index:
                    continue
                previous = state + ((predecessor - peg) << shifts[index])
                if distance[previous] < 0:
                    distance[previous] = next_distance
                    queue.append(previous)
    return distance


def lower_bound(initial):
    """Сумма точных расстояний проекций для непересекающихся групп."""
    ordered = [initial[disk] - 1 for disk in sorted(initial)]
    best = [0] * (len(ordered) + 1)
    costs = []
    for size in range(1, min(6, len(ordered)) + 1):
        distance = projected_distances(size)
        costs.append([distance[sum(peg << (3 * index)
                                  for index, peg in enumerate(ordered[start:start + size]))]
                      for start in range(len(ordered) - size + 1)])
    for end in range(1, len(best)):
        best[end] = max(best[end - size] + costs[size - 1][end - size]
                        for size in range(1, min(6, end) + 1))
    return best[-1]


def transfer_prefix(transfer, disks, steps, positions):
    length, blocks = transfer_plan(transfer)
    if steps == length:
        for disk in disks:
            positions[disk] = transfer.target
        return
    if steps == 0:
        return
    for block, cost, offset in blocks:
        subset = disks[offset:offset + block.count]
        transfer_prefix(block, subset, min(steps, cost), positions)
        steps -= cost
        if steps <= 0:
            break


def exact_moves(initial):
    """Поиск в ширину для небольших конфигураций."""
    disks = sorted(initial)
    start = tuple(initial[disk] for disk in disks)
    goal = (1,) * len(disks)
    queue = deque([start])
    parents = {start: None}
    while queue:
        state = queue.popleft()
        if state == goal:
            moves = []
            while parents[state] is not None:
                state, move = parents[state]
                moves.append(move)
            return list(reversed(moves))
        top = {}
        for index, peg in enumerate(state):
            top.setdefault(peg, index)
        for source, index in top.items():
            for target in EDGES[source]:
                if top.get(target, len(disks)) < index:
                    continue
                neighbor = state[:index] + (target,) + state[index + 1:]
                if neighbor not in parents:
                    parents[neighbor] = (state, (disks[index], target))
                    queue.append(neighbor)
    raise RuntimeError('Решение отсутствует')


class Hanoi:
    def __init__(self, initial):
        self.initial = initial
        self.optimal = len(initial) <= 6 or all(peg == 1 for peg in initial.values())
        self.moves = exact_moves(initial) if self.optimal else None
        self.stages = []
        if self.moves is not None:
            self.total = len(self.moves)
            self.minimum_lower_bound = self.total
            return
        disks = []
        for source in range(1, 9):
            landing = sorted(disk for disk, peg in initial.items() if peg == source)
            if landing and disks:
                self.add_stage(disks, previous, source,
                               tuple(range(1, 9)))
            if landing:
                disks.extend(landing)
                previous = source
        self.add_stage(disks, previous, 1, tuple(range(1, 9)))
        self.total = sum(length for _, _, length in self.stages)
        if self.total <= 10_000:
            self.remove_cycles()
        self.minimum_lower_bound = lower_bound(initial)
        self.optimal = self.total == self.minimum_lower_bound

    def add_stage(self, disks, source, target, pegs):
        transfer = Transfer(pegs, len(disks), source, target)
        self.stages.append((transfer, tuple(disks), transfer_plan(transfer)[0]))

    def remove_cycles(self):
        disks = tuple(self.initial)
        trail = []
        indexes = {}
        for step in range(self.total + 1):
            state = tuple(self.at(step).values())
            prior = indexes.get(state)
            if prior is not None:
                for discarded in trail[prior + 1:]:
                    del indexes[discarded]
                del trail[prior + 1:]
            else:
                indexes[state] = len(trail)
                trail.append(state)
        self.moves = []
        for before, after in zip(trail, trail[1:]):
            for disk, source, target in zip(disks, before, after):
                if source != target:
                    self.moves.append((disk, target))
                    break
        self.total = len(self.moves)

    def at(self, steps):
        positions = self.initial.copy()
        if self.moves is not None:
            positions.update(self.moves[:steps])
            return positions
        for transfer, disks, length in self.stages:
            transfer_prefix(transfer, disks, min(length, steps), positions)
            steps -= length
            if not steps:
                break
        return positions


def main():
    identifier = student_id()
    model = Hanoi(initial_positions(identifier))
    window = tk.Tk()
    window.title('Ханойские башни')
    colors = {disk: f'#{random.randrange(100, 231):02x}{random.randrange(140, 241):02x}'
                    f'{random.randrange(160, 251):02x}' for disk in model.initial}
    height = max(280, len(model.initial) * 10 + 90)
    canvas = tk.Canvas(window, width=890, height=height, bg='#f6f8fc', highlightthickness=0)
    canvas.pack(padx=10, pady=(10, 0))
    status = tk.StringVar()
    controls = ttk.Frame(window, padding=10)
    controls.pack()
    ttk.Label(window, textvariable=status).pack(pady=(0, 8))
    base = height - 35

    def x_at(peg):
        return 60 + 110 * (8 - peg)

    def draw_disk(disk, x, y):
        canvas.create_rectangle(x - disk / 2, y - 5, x + disk / 2, y + 5,
                                fill=colors[disk], outline='#35455a')
        canvas.create_text(x, y, text=str(disk), font=('Segoe UI', 7))

    def show(iteration):
        index = int(iteration)
        positions = model.at(index)
        airborne = None
        if iteration != index:
            after = model.at(index + 1)
            disk = next(disk for disk in positions if positions[disk] != after[disk])
            source = positions.pop(disk)
            target = after[disk]
            phase = float(iteration - index)
            x = x_at(source) + phase * (x_at(target) - x_at(source))
            airborne = disk, x
        canvas.delete('all')
        for peg in range(8, 0, -1):
            x = x_at(peg)
            canvas.create_line(x, 50, x, base, width=4, fill='#5a6b82')
            canvas.create_line(x - 47, base, x + 47, base, width=3, fill='#5a6b82')
            canvas.create_text(x, base + 17, text=str(peg))
            for level, disk in enumerate(sorted((d for d, p in positions.items() if p == peg), reverse=True)):
                draw_disk(disk, x, base - 6 - level * 10)
        if airborne is not None:
            draw_disk(*airborne, 26)
        milli = round(iteration * 1000)
        label = str(index) if iteration == index else f'{milli // 1000}.{milli % 1000:03}'
        suffix = ('    Минимум доказан' if model.optimal else
                  f'    Границы минимума: {model.minimum_lower_bound}–{model.total}')
        status.set(f'Итерация {label} / {model.total}{suffix}')

    def percentage(entry):
        try:
            value = Fraction(entry.get().replace(',', '.'))
            if not 0 <= value <= 100:
                raise ValueError
        except (ValueError, ZeroDivisionError):
            status.set('Введите процент от 0 до 100.')
        else:
            show(value * model.total / 100)

    ttk.Button(controls, text='Начало', command=lambda: show(0)).grid(row=1, column=0, padx=6)
    for column in range(1, 5):
        entry = ttk.Entry(controls, width=10, justify='center')
        entry.insert(0, identifier[(column - 1) * 2:column * 2])
        entry.grid(row=0, column=column, padx=6, pady=(0, 4))
        entry.bind('<Return>', lambda event, field=entry: percentage(field))
        ttk.Button(controls, text=f'Этап {column}', command=lambda field=entry: percentage(field)).grid(
            row=1, column=column, padx=6)
    ttk.Button(controls, text='Окончание', command=lambda: show(model.total)).grid(row=1, column=5, padx=6)
    show(0)
    window.mainloop()


if __name__ == '__main__':
    main()

