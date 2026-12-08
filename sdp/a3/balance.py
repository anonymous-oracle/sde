def balance(text: str) -> bool:
    balance = True
    if text == "":
        return balance
    stack = []
    for ch in text:
        if ch in {"(", "{", "["}:
            stack.append(ch)
        elif ch in {")", "]", "}"} and len(stack)==0:
            return False
        elif ch == ")":
            val = stack.pop()
            if not val == "(":
                balance = False
                break
        elif ch == "]":
            val = stack.pop()
            if not val == "[":
                balance = False
                break
        elif ch == "}":
            val = stack.pop()
            if not val == "{":
                balance = False
                break
    if len(stack) > 0:
        return False
    return balance
            


print(balance("""([]{})"""))
print(balance("""(]"""))
print(balance("""(("""))
print(balance(""")"""))
print(balance(""))
print(balance("""{[()]}x"""))