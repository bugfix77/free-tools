# deposit-calc-tools — 存款算账工具

存定期之前先算清三笔账：到期利息、降息少拿多少、提前支取亏多少。

## 功能

- `simple_interest` / `maturity_total`：定存利息与到期本息
- `rate_cut_cost`：利率下调的现金差价（如10万3年期1.75%→1.60%少拿450元）
- `compare_terms`：多期限方案按利息排序（3年 vs 5年谁划算一眼看清）
- `threshold_gap`：距大额存单认购起点还差多少钱
- `early_withdrawal_loss`：提前支取按活期计息的损失
- `daily_yield_interest`：货币基金万份收益换算
- `insurance_overage` / `split_across_banks`：存款保险50万上限检查与分行拆分

## 用法

```python
from deposit_calc_tools import rate_cut_cost, compare_terms

print(rate_cut_cost(100000, 1.75, 1.60, 3))   # 450.0
print(compare_terms(100000, [("3年", 1.663, 3), ("5年", 1.548, 5)]))
```

纯标准库、无网络请求；利率由使用者按银行挂牌价输入。本工具只做算术，不构成投资建议。

测试：13项，全部通过（`python3 -m unittest`）。
