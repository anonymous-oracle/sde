def total_to(n: int) -> int:
    total = 0
    if n==0:
        return total
    for i in range(1, n+1):
        total += i
    return total

for i in range(1, 6):
    k = total_to(i)
    tag = "small"
    if k > 6:
        tag = "big"
    print(f"{i} {k} {tag}")

print(total_to(0))