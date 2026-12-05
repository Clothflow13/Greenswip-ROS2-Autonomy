def control(error, previous, vmax=0.5, wmax=0.8):
    if error is None or vmax <= 0 or wmax <= 0:
        return 0.0, 0.0
    e = max(-1.0, min(1.0, error))
    if abs(e) <= 0.05:
        return vmax, 0.0
    turn = 0.7 * previous - 0.3 * wmax * e
    turn = max(-wmax, min(wmax, turn))
    return vmax * (1.0 - 0.75 * abs(turn) / wmax), turn
