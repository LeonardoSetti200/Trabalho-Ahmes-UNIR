import sys

# André do Nascimento Barroso, Leonardo Setti, Walace, Ricardo Alves

MAX_BITS = 8
MAX = 1 << MAX_BITS         
MASK = MAX - 1              

NOP = 0x00
STA = 0x10
LDA = 0x20
ADD = 0x30
OR  = 0x40
AND = 0x50
NOT = 0x60
JMP = 0x80
JN  = 0x90
JZ  = 0xA0
HLT = 0xF0
SUB = 0x70           
JP  = 0x91           
JV  = 0x92           
JNV = 0x93           
JNZ = 0xA1           
JC  = 0xB0           
JNC = 0xB1           
JB  = 0xB2           
JNB = 0xB3           
SHR = 0xE0           
SHL = 0xE1           
ROR = 0xE2           
ROL = 0xE3           

def to_signed(x: int) -> int:
    x &= MASK
    return x - MAX if x & 0x80 else x

class AhmesCPU:
    def __init__(self, mem=None):
        self.pc = 0
        self.ac = 0
        self.mem = [0]*MAX
        self.flag_Z = True   
        self.flag_N = False  
        self.flag_C = False  
        self.flag_V = False  
        self.flag_B = False  
        if mem is not None:
            for i, v in enumerate(mem[:MAX]):
                self.mem[i] = v & MASK

    def _set_ZN(self, v: int):
        v &= MASK
        self.flag_Z = (v == 0)
        self.flag_N = bool(v & 0x80)

    def _flags_add(self, a: int, b: int, r: int):
        # a + b -> r (8 bits)
        s = a + b
        self.flag_C = (s > 0xFF)
        self.flag_V = bool((~(a ^ b) & (a ^ r) & 0x80))
        self.flag_B = False
        self._set_ZN(r)

    def _flags_sub(self, a: int, b: int, r: int):
        self.flag_B = (a & 0xFF) < (b & 0xFF)   
        self.flag_V = bool(((a ^ b) & (a ^ r) & 0x80))
        self.flag_C = False
        self._set_ZN(r)

    def _flags_logic(self, r: int):
        self.flag_C = False
        self.flag_V = False
        self.flag_B = False
        self._set_ZN(r)

    def load_from_file(self, path: str):
        data = []
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                data.append(int(line) & MASK)
        for i, v in enumerate(data[:MAX]):
            self.mem[i] = v

    def dump_memory_grid(self, cols=8, rows=32):
        lines = []
        idx = 0
        for r in range(rows):
            row = []
            for c in range(cols):
                if idx < MAX:
                    row.append(f"{idx:03}:{self.mem[idx]:3}")
                idx += 1
            lines.append('  '.join(row))
        return '\n'.join(lines)

    def step(self, trace=False):
        op = self.mem[self.pc]

        if op == NOP:
            if trace: print(f"PC={self.pc:03}  NOP")
            self.pc = (self.pc + 1) & MASK

        elif op == NOT:
            old = self.ac
            self.ac = (~self.ac) & MASK
            self._flags_logic(self.ac)
            if trace: print(f"PC={self.pc:03}  NOT        ; AC <- ~AC ({old:3} -> {self.ac:3}) Z={self.flag_Z} N={self.flag_N}")
            self.pc = (self.pc + 1) & MASK

        elif op == SHR:
            old = self.ac
            newC = bool(self.ac & 0x01)
            self.ac = (self.ac >> 1) & MASK          
            self.flag_C = newC
            self.flag_V = False
            self.flag_B = False
            self._set_ZN(self.ac)
            if trace: print(f"PC={self.pc:03}  SHR        ; AC>>1, C<-b0({int(newC)}), AC {old:3}->{self.ac:3}")
            self.pc = (self.pc + 1) & MASK

        elif op == SHL:
            old = self.ac
            newC = bool((self.ac >> 7) & 0x01)
            self.ac = ((self.ac << 1) & MASK)        
            self.flag_C = newC
            self.flag_V = False
            self.flag_B = False
            self._set_ZN(self.ac)
            if trace: print(f"PC={self.pc:03}  SHL        ; AC<<1, C<-b7({int(newC)}), AC {old:3}->{self.ac:3}")
            self.pc = (self.pc + 1) & MASK

        elif op == ROR:
            old = self.ac
            newC = bool(self.ac & 0x01)
            self.ac = ((self.ac >> 1) | ((1 if self.flag_C else 0) << 7)) & MASK
            self.flag_C = newC
            self.flag_V = False
            self.flag_B = False
            self._set_ZN(self.ac)
            if trace: print(f"PC={self.pc:03}  ROR        ; rot dir via C, AC {old:3}->{self.ac:3}, C={int(self.flag_C)}")
            self.pc = (self.pc + 1) & MASK

        elif op == ROL:
            old = self.ac
            newC = bool((self.ac >> 7) & 0x01)
            self.ac = (((self.ac << 1) & MASK) | (1 if self.flag_C else 0)) & MASK
            self.flag_C = newC
            self.flag_V = False
            self.flag_B = False
            self._set_ZN(self.ac)
            if trace: print(f"PC={self.pc:03}  ROL        ; rot esq via C, AC {old:3}->{self.ac:3}, C={int(self.flag_C)}")
            self.pc = (self.pc + 1) & MASK

        elif op == HLT:
            if trace: print(f"PC={self.pc:03}  HLT")
            return False  

        elif op in (STA, LDA, ADD, OR, AND, SUB,
                    JMP, JN, JP, JV, JNV, JZ, JNZ, JC, JNC, JB, JNB):
            addr = self.mem[(self.pc + 1) & MASK]

            if op == STA:
                if trace: print(f"PC={self.pc:03}  STA {addr:03}   ; mem[{addr}] = AC({self.ac:3})")
                self.mem[addr] = self.ac & MASK
                self.pc = (self.pc + 2) & MASK

            elif op == LDA:
                self.ac = self.mem[addr] & MASK
                self._flags_logic(self.ac)  
                if trace: print(f"PC={self.pc:03}  LDA {addr:03}   ; AC <- mem[{addr}]({self.ac:3}) Z={self.flag_Z} N={self.flag_N}")
                self.pc = (self.pc + 2) & MASK

            elif op == ADD:
                a, b = self.ac & MASK, self.mem[addr] & MASK
                r = (a + b) & MASK
                self.ac = r
                self._flags_add(a, b, r)
                if trace: print(f"PC={self.pc:03}  ADD {addr:03}   ; AC({a:3}) += mem[{addr}]({b:3}) -> {r:3} C={int(self.flag_C)} V={int(self.flag_V)} Z={self.flag_Z} N={self.flag_N}")
                self.pc = (self.pc + 2) & MASK

            elif op == SUB:
                a, b = self.ac & MASK, self.mem[addr] & MASK
                r = (a - b) & MASK
                self.ac = r
                self._flags_sub(a, b, r)
                if trace: print(f"PC={self.pc:03}  SUB {addr:03}   ; AC({a:3}) -= mem[{addr}]({b:3}) -> {r:3} B={int(self.flag_B)} V={int(self.flag_V)} Z={self.flag_Z} N={self.flag_N}")
                self.pc = (self.pc + 2) & MASK

            elif op == OR:
                a, b = self.ac & MASK, self.mem[addr] & MASK
                self.ac = (a | b) & MASK
                self._flags_logic(self.ac)
                if trace: print(f"PC={self.pc:03}  OR  {addr:03}   ; AC |= mem[{addr}] -> {self.ac:3} Z={self.flag_Z} N={self.flag_N}")
                self.pc = (self.pc + 2) & MASK

            elif op == AND:
                a, b = self.ac & MASK, self.mem[addr] & MASK
                self.ac = (a & b) & MASK
                self._flags_logic(self.ac)
                if trace: print(f"PC={self.pc:03}  AND {addr:03}   ; AC &= mem[{addr}] -> {self.ac:3} Z={self.flag_Z} N={self.flag_N}")
                self.pc = (self.pc + 2) & MASK

            elif op == JMP:
                if trace: print(f"PC={self.pc:03}  JMP {addr:03}")
                self.pc = addr & MASK

            elif op == JN:
                cond = self.flag_N
                if trace: print(f"PC={self.pc:03}  JN  {addr:03}   ; N={int(self.flag_N)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JP:
                cond = not self.flag_N
                if trace: print(f"PC={self.pc:03}  JP  {addr:03}   ; N={int(self.flag_N)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JV:
                cond = self.flag_V
                if trace: print(f"PC={self.pc:03}  JV  {addr:03}   ; V={int(self.flag_V)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JNV:
                cond = not self.flag_V
                if trace: print(f"PC={self.pc:03}  JNV {addr:03}   ; V={int(self.flag_V)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JZ:
                cond = self.flag_Z
                if trace: print(f"PC={self.pc:03}  JZ  {addr:03}   ; Z={int(self.flag_Z)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JNZ:
                cond = not self.flag_Z
                if trace: print(f"PC={self.pc:03}  JNZ {addr:03}   ; Z={int(self.flag_Z)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JC:
                cond = self.flag_C
                if trace: print(f"PC={self.pc:03}  JC  {addr:03}   ; C={int(self.flag_C)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JNC:
                cond = not self.flag_C
                if trace: print(f"PC={self.pc:03}  JNC {addr:03}   ; C={int(self.flag_C)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JB:
                cond = self.flag_B
                if trace: print(f"PC={self.pc:03}  JB  {addr:03}   ; B={int(self.flag_B)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

            elif op == JNB:
                cond = not self.flag_B
                if trace: print(f"PC={self.pc:03}  JNB {addr:03}   ; B={int(self.flag_B)} -> {'jump' if cond else 'no jump'}")
                self.pc = (addr if cond else (self.pc + 2)) & MASK

        else:
            raise ValueError(f"Invalid opcode {op} at address {self.pc}")

        return True  # continue

    def run(self, max_steps=10000, trace=False):
        steps = 0
        while steps < max_steps:
            if not self.step(trace=trace):
                break
            steps += 1
        return steps

    def status(self):
        return {
            'PC': self.pc & MASK,
            'AC_unsigned': self.ac & MASK,
            'AC_signed': to_signed(self.ac),
            'flags': {
                'Z': self.flag_Z,
                'N': self.flag_N,
                'C': self.flag_C,
                'V': self.flag_V,
                'B': self.flag_B,
            }
        }

def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    mem_file = 'mem.txt'
    trace = False
    for a in argv:
        if a == '--trace':
            trace = True
        else:
            mem_file = a

    cpu = AhmesCPU()
    try:
        cpu.load_from_file(mem_file)
    except FileNotFoundError:
        print(f"Arquivo de memória '{mem_file}' não encontrado.")
        return 2

    print("\nMemória (antes):\n" + cpu.dump_memory_grid())
    print("\nExecutando...\n")
    cpu.run(trace=trace)
    st = cpu.status()
    print("\nMemória (depois):\n" + cpu.dump_memory_grid())
    print("\nRegistradores e Flags:")
    print(f"PC = {st['PC']}")
    print(f"AC (unsigned) = {st['AC_unsigned']}")
    print(f"AC (signed)   = {st['AC_signed']}")
    print(f"Z={st['flags']['Z']}  N={st['flags']['N']}  C={st['flags']['C']}  V={st['flags']['V']}  B={st['flags']['B']}")

if __name__ == '__main__':
    main()
