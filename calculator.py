def calc_final_price(food_price, min_order, delivery_tip, coupon_discount, coupon_min):
    if food_price < min_order:                       # 음식금액이 최소주문금액보다 적으면
        shortage = min_order - food_price            # 부족금액 = 최소주문금액 - 음식금액
        return False, shortage, 0, None              # 주문 불가: 할인 0, 최종 결제금액 없음(None)
    if food_price >= coupon_min:                     # 쿠폰 최소금액을 넘겼으면
        applied_discount = coupon_discount           # 쿠폰 할인을 적용합니다.
    else:                                            # 못 넘겼으면
        applied_discount = 0                         # 할인은 0원입니다.
    final_price = food_price + delivery_tip - applied_discount  # 최종 결제금액 = 음식금액 + 배달팁 - 쿠폰할인
    if final_price < 0:                              # 0원 미만이 되면
        final_price = 0                              # 0원으로 맞춥니다.
    return True, 0, applied_discount, final_price

def compare(food, extras, methods, member):
    rows = []
    for method in methods:
        for name, extra in extras:
            total = food + extra
            tip = method['member_fee' if member else 'nonmember_fee']
            ok, shortage, discount, final = calc_final_price(total, method['min_order'], tip, method['discount'], method['coupon_min'])
            rows.append(dict(method=method['delivery_type'], extra=name, food=total, tip=tip, discount=discount, final=final, shortage=shortage))
    return rows

def best(rows):
    valid = [r for r in rows if r['final'] is not None]
    if not valid: return []
    low = min(r['final'] for r in valid)
    return [r for r in valid if r['final']==low]
