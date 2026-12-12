#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""纯标准库 QR 码编码器（字节模式，版本 1-10，纠错等级 L/M/Q/H）。

77工作室免费工具 qr_tools 的内置引擎：不依赖任何第三方库，
生成的二维码可用任意扫码 App / OpenCV / zbar 解码（已交叉验证）。

实现要点：
- GF(256) Reed-Solomon 纠错（本原多项式 0x11d）
- 字节模式编码（UTF-8），自动选择最小可用版本
- 8 种掩码逐一评分（ISO 18004 四条惩罚规则），选最优
- 格式信息 BCH(15,5)、版本信息 BCH(18,6)（版本>=7）
- 纠错分块表与对齐图案位置按 ISO/IEC 18004 标准表
"""

# 纠错表: version -> level -> (每块纠错码字数, [(块数, 每块数据码字数), ...])
ECC_TABLE = {
    1: {"L": (7, [(1, 19)]), "M": (10, [(1, 16)]), "Q": (13, [(1, 13)]), "H": (17, [(1, 9)])},
    2: {"L": (10, [(1, 34)]), "M": (16, [(1, 28)]), "Q": (22, [(1, 22)]), "H": (28, [(1, 16)])},
    3: {"L": (15, [(1, 55)]), "M": (26, [(1, 44)]), "Q": (18, [(2, 17)]), "H": (22, [(2, 13)])},
    4: {"L": (20, [(1, 80)]), "M": (18, [(2, 32)]), "Q": (26, [(2, 24)]), "H": (16, [(4, 9)])},
    5: {"L": (26, [(1, 108)]), "M": (24, [(2, 43)]), "Q": (18, [(2, 15), (2, 16)]), "H": (22, [(2, 11), (2, 12)])},
    6: {"L": (18, [(2, 68)]), "M": (16, [(4, 27)]), "Q": (24, [(4, 19)]), "H": (28, [(4, 15)])},
    7: {"L": (20, [(2, 78)]), "M": (18, [(4, 31)]), "Q": (18, [(2, 14), (4, 15)]), "H": (26, [(4, 13), (1, 14)])},
    8: {"L": (24, [(2, 97)]), "M": (22, [(2, 38), (2, 39)]), "Q": (22, [(4, 18), (2, 19)]), "H": (26, [(4, 14), (2, 15)])},
    9: {"L": (30, [(2, 116)]), "M": (22, [(3, 36), (2, 37)]), "Q": (20, [(4, 16), (4, 17)]), "H": (24, [(4, 12), (4, 13)])},
    10: {"L": (18, [(2, 68), (2, 69)]), "M": (26, [(4, 43), (1, 44)]), "Q": (24, [(6, 19), (2, 20)]), "H": (28, [(6, 15), (2, 16)])},
}

ALIGNMENT_POS = {
    1: [], 2: [6, 18], 3: [6, 22], 4: [6, 26], 5: [6, 30], 6: [6, 34],
    7: [6, 22, 38], 8: [6, 24, 42], 9: [6, 26, 46], 10: [6, 28, 50],
}

REMAINDER_BITS = {1: 0, 2: 7, 3: 7, 4: 7, 5: 7, 6: 7, 7: 0, 8: 0, 9: 0, 10: 0}

EC_FORMAT_BITS = {"L": 0b01, "M": 0b00, "Q": 0b11, "H": 0b10}

# ---------- GF(256) ----------
_EXP = [0] * 512
_LOG = [0] * 256
_x = 1
for _i in range(255):
    _EXP[_i] = _x
    _LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _EXP[_i] = _EXP[_i - 255]


def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return _EXP[_LOG[a] + _LOG[b]]


def _rs_generator(deg):
    poly = [1]
    for i in range(deg):
        poly = _poly_mul(poly, [1, _EXP[i]])
    return poly


def _poly_mul(p, q):
    out = [0] * (len(p) + len(q) - 1)
    for i, a in enumerate(p):
        for j, b in enumerate(q):
            out[i + j] ^= _gf_mul(a, b)
    return out


def _rs_encode(data, ec_len):
    gen = _rs_generator(ec_len)
    res = list(data) + [0] * ec_len
    for i in range(len(data)):
        coef = res[i]
        if coef:
            for j, g in enumerate(gen):
                res[i + j] ^= _gf_mul(g, coef)
    return res[len(data):]


# ---------- 数据编码 ----------
class _BitBuffer:
    def __init__(self):
        self.bits = []

    def append(self, value, length):
        for i in range(length - 1, -1, -1):
            self.bits.append((value >> i) & 1)

    def __len__(self):
        return len(self.bits)

    def to_bytes(self):
        out = []
        for i in range(0, len(self.bits), 8):
            byte = 0
            for b in self.bits[i:i + 8]:
                byte = (byte << 1) | b
            out.append(byte)
        return out


def _data_capacity(version, level):
    _, groups = ECC_TABLE[version][level]
    return sum(n * d for n, d in groups)


def _char_count_bits(version):
    return 8 if version <= 9 else 16


def _make_data_codewords(data_bytes, version, level):
    capacity = _data_capacity(version, level)
    buf = _BitBuffer()
    buf.append(0b0100, 4)  # 字节模式
    buf.append(len(data_bytes), _char_count_bits(version))
    for b in data_bytes:
        buf.append(b, 8)
    # 终止符与填充
    terminator = min(4, capacity * 8 - len(buf))
    buf.append(0, terminator)
    while len(buf) % 8:
        buf.append(0, 1)
    pads = [0xEC, 0x11]
    i = 0
    while len(buf) < capacity * 8:
        buf.append(pads[i % 2], 8)
        i += 1
    return buf.to_bytes()


def _interleave(data_codewords, version, level):
    ec_len, groups = ECC_TABLE[version][level]
    blocks = []
    pos = 0
    for num_blocks, data_per_block in groups:
        for _ in range(num_blocks):
            block = data_codewords[pos:pos + data_per_block]
            pos += data_per_block
            blocks.append((block, _rs_encode(block, ec_len)))
    out = []
    max_data = max(len(b) for b, _ in blocks)
    for i in range(max_data):
        for block, _ in blocks:
            if i < len(block):
                out.append(block[i])
    for i in range(ec_len):
        for _, ec in blocks:
            out.append(ec[i])
    return out


# ---------- 矩阵构建 ----------
def _new_matrix(version):
    size = version * 4 + 17
    matrix = [[None] * size for _ in range(size)]
    return matrix, size


def _place_function_patterns(matrix, version):
    size = len(matrix)

    def set_module(x, y, dark):
        if 0 <= x < size and 0 <= y < size:
            matrix[y][x] = dark

    # 定位图案 + 分隔符
    for cx, cy in ((3, 3), (size - 4, 3), (3, size - 4)):
        for dy in range(-4, 5):
            for dx in range(-4, 5):
                dist = max(abs(dx), abs(dy))
                set_module(cx + dx, cy + dy, dist != 2 and dist != 4)
    # 时序图案
    for i in range(size):
        if matrix[6][i] is None:
            matrix[6][i] = (i % 2 == 0)
        if matrix[i][6] is None:
            matrix[i][6] = (i % 2 == 0)
    # 对齐图案
    pos = ALIGNMENT_POS[version]
    for cy in pos:
        for cx in pos:
            # 仅跳过与三个定位图案重叠的组合（中心落在时序图案上仍须绘制）
            if (cx, cy) in ((pos[0], pos[0]), (pos[0], pos[-1]), (pos[-1], pos[0])):
                continue
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    set_module(cx + dx, cy + dy, max(abs(dx), abs(dy)) != 1)
    # 预留格式信息区（先占位，掩码确定后写入）
    for i in range(9):
        if matrix[8][i] is None:
            matrix[8][i] = False
        if matrix[i][8] is None:
            matrix[i][8] = False
    for i in range(8):
        if matrix[8][size - 1 - i] is None:
            matrix[8][size - 1 - i] = False
        if matrix[size - 1 - i][8] is None:
            matrix[size - 1 - i][8] = False
    # 深色模块
    matrix[size - 8][8] = True
    # 版本信息区（>=7）
    if version >= 7:
        for i in range(6):
            for j in range(3):
                matrix[i][size - 11 + j] = False
                matrix[size - 11 + j][i] = False
    return matrix


def _place_data(matrix, codewords, version):
    size = len(matrix)
    bits = []
    for cw in codewords:
        for i in range(7, -1, -1):
            bits.append((cw >> i) & 1)
    bits.extend([0] * REMAINDER_BITS[version])
    idx = 0
    upward = True
    col = size - 1
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for c in (col, col - 1):
                if matrix[row][c] is None:
                    matrix[row][c] = bool(bits[idx]) if idx < len(bits) else False
                    idx += 1
        upward = not upward
        col -= 2
    return matrix


def _mask_bit(mask, x, y):
    if mask == 0:
        return (x + y) % 2 == 0
    if mask == 1:
        return y % 2 == 0
    if mask == 2:
        return x % 3 == 0
    if mask == 3:
        return (x + y) % 3 == 0
    if mask == 4:
        return (x // 3 + y // 2) % 2 == 0
    if mask == 5:
        return (x * y) % 2 + (x * y) % 3 == 0
    if mask == 6:
        return ((x * y) % 2 + (x * y) % 3) % 2 == 0
    return ((x + y) % 2 + (x * y) % 3) % 2 == 0


def _apply_mask(matrix, function_map, mask):
    size = len(matrix)
    out = [row[:] for row in matrix]
    for y in range(size):
        for x in range(size):
            if not function_map[y][x] and _mask_bit(mask, x, y):
                out[y][x] = not out[y][x]
    return out


def _format_bits(level, mask):
    data = (EC_FORMAT_BITS[level] << 3) | mask
    rem = data
    for _ in range(10):
        rem = (rem << 1) ^ ((rem >> 9) * 0x537)
    return ((data << 10) | rem) ^ 0x5412


def _version_bits(version):
    rem = version
    for _ in range(12):
        rem = (rem << 1) ^ ((rem >> 11) * 0x1F25)
    return (version << 12) | rem


def _place_format(matrix, level, mask):
    size = len(matrix)
    bits = _format_bits(level, mask)

    def bit(i):
        return bool((bits >> i) & 1)

    # 左上副本（沿路径 LSB 在前）
    positions_a = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
                   (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    for i, (x, y) in enumerate(positions_a):
        matrix[y][x] = bit(i)
    # 右上副本：最右端为 bit0；左下副本：最下端为 bit14
    for i in range(8):
        matrix[8][size - 1 - i] = bit(i)
    for i in range(7):
        matrix[size - 1 - i][8] = bit(14 - i)
    matrix[size - 8][8] = True
    return matrix


def _place_version(matrix, version):
    if version < 7:
        return matrix
    size = len(matrix)
    bits = _version_bits(version)
    for i in range(18):
        bit = bool((bits >> i) & 1)
        matrix[i // 3][size - 11 + i % 3] = bit
        matrix[size - 11 + i % 3][i // 3] = bit
    return matrix


# ---------- 掩码评分（ISO 18004） ----------
def _penalty(matrix):
    size = len(matrix)
    score = 0
    # 规则1：行列连续同色
    for line in list(matrix) + [[matrix[y][x] for y in range(size)] for x in range(size)]:
        run_color = line[0]
        run_len = 1
        for cell in line[1:]:
            if cell == run_color:
                run_len += 1
            else:
                if run_len >= 5:
                    score += 3 + (run_len - 5)
                run_color = cell
                run_len = 1
        if run_len >= 5:
            score += 3 + (run_len - 5)
    # 规则2：2x2 同色块
    for y in range(size - 1):
        for x in range(size - 1):
            if matrix[y][x] == matrix[y][x + 1] == matrix[y + 1][x] == matrix[y + 1][x + 1]:
                score += 3
    # 规则3：类似定位图案的 1:1:3:1:1 序列
    pattern1 = [True, False, True, True, True, False, True, False, False, False, False]
    pattern2 = [False, False, False, False, True, False, True, True, True, False, True]
    for line in list(matrix) + [[matrix[y][x] for y in range(size)] for x in range(size)]:
        for i in range(size - 10):
            window = line[i:i + 11]
            if window == pattern1 or window == pattern2:
                score += 40
    # 规则4：深色模块比例
    dark = sum(sum(1 for c in row if c) for row in matrix)
    ratio = dark * 100 / (size * size)
    score += int(abs(ratio - 50) / 5) * 10
    return score


# ---------- 对外接口 ----------
def encode(text, level="M"):
    """把文本编码为 QR 矩阵（True=深色模块）。自动选择最小版本与最优掩码。

    返回 (matrix, version)。文本过长（超过版本10容量）抛 ValueError。
    """
    level = level.upper()
    if level not in ECC_TABLE[1]:
        raise ValueError("纠错等级只能是 L/M/Q/H")
    data = text.encode("utf-8")
    version = None
    for v in range(1, 11):
        needed_bits = 4 + _char_count_bits(v) + len(data) * 8
        if needed_bits <= _data_capacity(v, level) * 8:
            version = v
            break
    if version is None:
        raise ValueError(
            f"内容过长：{len(data)} 字节超过版本10-{level} 的容量"
            f"（约 {_data_capacity(10, level) - 2} 字节），请缩短内容或降低纠错等级")
    codewords = _interleave(_make_data_codewords(data, version, level), version, level)
    base, _ = _new_matrix(version)
    base = _place_function_patterns(base, version)
    function_map = [[cell is not None for cell in row] for row in base]
    base = _place_data(base, codewords, version)
    base = _place_version(base, version)
    best = None
    best_score = None
    for mask in range(8):
        candidate = _apply_mask(base, function_map, mask)
        candidate = _place_format(candidate, level, mask)
        score = _penalty(candidate)
        if best_score is None or score < best_score:
            best, best_score = candidate, score
    return best, version


def matrix_to_png_bytes(matrix, scale=10, border=4):
    """把矩阵渲染为 PNG 字节（纯标准库 zlib 写出 8 位灰度 PNG）。"""
    import struct
    import zlib

    size = len(matrix)
    dim = (size + border * 2) * scale
    raw = bytearray()
    for y in range(dim):
        raw.append(0)  # filter: none
        my = y // scale - border
        for x in range(dim):
            mx = x // scale - border
            dark = 0 <= mx < size and 0 <= my < size and matrix[my][mx]
            raw.append(0 if dark else 255)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    ihdr = struct.pack(">IIBBBBB", dim, dim, 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


def matrix_to_text(matrix, border=2):
    """把矩阵渲染为终端文本（预览用）。"""
    size = len(matrix)
    lines = []
    for y in range(-border, size + border):
        row = ""
        for x in range(-border, size + border):
            dark = 0 <= x < size and 0 <= y < size and matrix[y][x]
            row += "██" if dark else "  "
        lines.append(row)
    return "\n".join(lines)
