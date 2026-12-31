#!/usr/bin/env python

def main():
    menu_display()


def menu_display():
    items = [
        'one',
        'two',
        'three',
    ]
    menu_items = [
        (i+1, items[i])
        for i in range(len(items))
    ]
    for i, item in menu_items:
        print(i, item)
    selection = input('Select an option: ')
    try:
        number = int(selection)
        number -= 1
        item = items[number]
    except Exception:
        return None
    print(f"You have chosen... {item}")


if __name__ == '__main__':
    main()
