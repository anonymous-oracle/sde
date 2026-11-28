from week2.estimator import time_in_system_s

def times_in_system(arrival_s, service_s):
    if len(arrival_s) != len(service_s):
        raise ValueError
    if sorted(arrival_s) != arrival_s:
        raise ValueError
    service_start_b = []
    finish_f = []
    time_in_system_T = []
    for idx in range(len(arrival_s)):
        if arrival_s[idx] < 0:
            raise ValueError
        if idx == 0:
            b = arrival_s[idx]
        else:
            b = max(arrival_s[idx], finish_f[idx-1])
        service_start_b.append(b)
        f = b + service_s[idx]
        T = f - arrival_s[idx]
        finish_f.append(f)
        time_in_system_T.append(T)
    return time_in_system_T

def simulate(rate_per_s, mean_service_s, n, seed):
    for val in [rate_per_s, mean_service_s, n]:
        if val < 0:
            raise ValueError
    average_gap = 1 / rate_per_s
    
