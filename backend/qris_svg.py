"""Minimal pure-Python ISO/IEC 18004 QR Code (Version 5-L, 37x37) SVG generator."""

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a: int, b: int) -> int:
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_gen_poly(nsym: int) -> list[int]:
    g = [1]
    for i in range(nsym):
        nxt = [0] * (len(g) + 1)
        for j, gj in enumerate(g):
            nxt[j] ^= gj
            nxt[j + 1] ^= _gf_mul(gj, _GF_EXP[i])
        g = nxt
    return g


def _rs_encode(data: list[int], nsym: int) -> list[int]:
    gen = _rs_gen_poly(nsym)
    res = list(data) + [0] * nsym
    for i in range(len(data)):
        coef = res[i]
        if coef != 0:
            for j in range(1, len(gen)):
                res[i + j] ^= _gf_mul(gen[j], coef)
    return res[len(data):]


def _make_v5_codewords(payload_bytes: bytes) -> list[int]:
    data = payload_bytes[:105]
    bits: list[int] = []

    def push_bits(val: int, count: int):
        for b in range(count - 1, -1, -1):
            bits.append((val >> b) & 1)

    push_bits(0b0100, 4)
    push_bits(len(data), 8)
    for byte_val in data:
        push_bits(byte_val, 8)
    rem = 108 * 8 - len(bits)
    push_bits(0, min(4, rem))
    while len(bits) % 8 != 0:
        bits.append(0)

    cw: list[int] = []
    for i in range(0, len(bits), 8):
        val = 0
        for b in bits[i:i + 8]:
            val = (val << 1) | b
        cw.append(val)

    pad_bytes = [0xEC, 0x11]
    idx = 0
    while len(cw) < 108:
        cw.append(pad_bytes[idx & 1])
        idx += 1

    ec = _rs_encode(cw, 26)
    return cw + ec


def _draw_finder(mat: list[list[int | None]], r0: int, c0: int):
    for dr in range(-1, 8):
        for dc in range(-1, 8):
            r, c = r0 + dr, c0 + dc
            if 0 <= r < 37 and 0 <= c < 37:
                if dr in (-1, 7) or dc in (-1, 7):
                    mat[r][c] = 0
                elif dr in (0, 6) or dc in (0, 6) or (2 <= dr <= 4 and 2 <= dc <= 4):
                    mat[r][c] = 1
                else:
                    mat[r][c] = 0


def _draw_align(mat: list[list[int | None]], r0: int, c0: int):
    for dr in range(-2, 3):
        for dc in range(-2, 3):
            r, c = r0 + dr, c0 + dc
            if dr in (-2, 2) or dc in (-2, 2) or (dr == 0 and dc == 0):
                mat[r][c] = 1
            else:
                mat[r][c] = 0


def _encode_qr_v5_matrix(payload: str) -> list[list[int]]:
    size = 37
    mat: list[list[int | None]] = [[None] * size for _ in range(size)]

    _draw_finder(mat, 0, 0)
    _draw_finder(mat, 0, size - 7)
    _draw_finder(mat, size - 7, 0)
    _draw_align(mat, 30, 30)

    for i in range(8, size - 8):
        bit = 1 if i % 2 == 0 else 0
        if mat[6][i] is None:
            mat[6][i] = bit
        if mat[i][6] is None:
            mat[i][6] = bit

    mat[size - 8][8] = 1

    for i in range(9):
        if mat[8][i] is None:
            mat[8][i] = 0
        if mat[i][8] is None:
            mat[i][8] = 0
    for i in range(8):
        if mat[8][size - 1 - i] is None:
            mat[8][size - 1 - i] = 0
        if mat[size - 1 - i][8] is None:
            mat[size - 1 - i][8] = 0

    codewords = _make_v5_codewords(payload.encode("utf-8"))
    stream: list[int] = []
    for byte_val in codewords:
        for b in range(7, -1, -1):
            stream.append((byte_val >> b) & 1)
    stream.extend([0] * 7)

    bit_idx = 0
    col = size - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        rows = range(size - 1, -1, -1) if upward else range(size)
        for row in rows:
            for dc in (0, -1):
                c = col + dc
                if mat[row][c] is None:
                    bit = stream[bit_idx] if bit_idx < len(stream) else 0
                    bit_idx += 1
                    if (row + c) % 2 == 0:
                        bit ^= 1
                    mat[row][c] = bit
        upward = not upward
        col -= 2

    fmt = 0b111011111000100
    fmt_bits = [(fmt >> i) & 1 for i in range(14, -1, -1)]
    coords1 = [(8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8), (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8)]
    coords2 = [(size - 1, 8), (size - 2, 8), (size - 3, 8), (size - 4, 8), (size - 5, 8), (size - 6, 8), (size - 7, 8), (8, size - 8), (8, size - 7), (8, size - 6), (8, size - 5), (8, size - 4), (8, size - 3), (8, size - 2), (8, size - 1)]
    for i, (r, c) in enumerate(coords1):
        mat[r][c] = fmt_bits[i]
    for i, (r, c) in enumerate(coords2):
        mat[r][c] = fmt_bits[i]

    return [[int(cell or 0) for cell in row] for row in mat]


def generate_qr_svg(payload: str) -> str:
    mat = _encode_qr_v5_matrix(payload)
    n = len(mat)
    margin = 2
    vb = n + margin * 2
    rects = []
    for r in range(n):
        for c in range(n):
            if mat[r][c]:
                rects.append(f'<rect x="{c + margin}" y="{r + margin}" width="1" height="1"/>')
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {vb} {vb}" '
        f'shape-rendering="crispEdges" class="w-full h-full">'
        f'<rect width="{vb}" height="{vb}" fill="#FFFFFF"/>'
        f'<g fill="#111111">{"".join(rects)}</g>'
        f'</svg>'
    )
