import random
import hashlib

MEMORY_SIZE = 4096  # 64x64 grid for visualization
MUTATION_RATE = 0.005 # Chance of mutation per MOV

class Instruction:
    def __init__(self, opcode="NOP", arg1_mode="#", arg1_val=0, arg2_mode="#", arg2_val=0):
        self.opcode = opcode
        self.arg1_mode = arg1_mode  # '#': IMM, '$': REL, '@': IND
        self.arg1_val = arg1_val
        self.arg2_mode = arg2_mode
        self.arg2_val = arg2_val

    def __repr__(self):
        return f"{self.opcode} {self.arg1_mode}{self.arg1_val}, {self.arg2_mode}{self.arg2_val}"

    def copy(self):
        return Instruction(self.opcode, self.arg1_mode, self.arg1_val, self.arg2_mode, self.arg2_val)

    def to_tuple(self):
        return (self.opcode, self.arg1_mode, self.arg1_val, self.arg2_mode, self.arg2_val)

class VCPU:
    def __init__(self, memory_size=MEMORY_SIZE):
        self.memory_size = memory_size
        self.memory = [Instruction() for _ in range(memory_size)]
        self.processes = [] # List of PC (int)
        self.is_equal_flag = False

        # Stats / Viz
        self.species_colors = {}
        self.memory_owners = [None] * memory_size # To track who wrote what

    def add_process(self, address):
        self.processes.append(address % self.memory_size)

    def get_value(self, mode, val, pc):
        if mode == '#': # Immediate
            return val
        elif mode == '$': # Relative
            addr = (pc + val) % self.memory_size
            # By convention, when reading a value from memory with REL/IND,
            # we often read one of the arguments. Let's say we read the 'B' value (arg2).
            # But the text says "Instruction Set... simple instructions".
            # For simplicity, let's say 'MOV' copies the whole instruction.
            # But 'ADD' needs numbers.
            # Let's define: get_value returns the arg1_val of the target instruction if not immediate?
            # Or maybe just the integer value if we treat memory as int array sometimes?
            # Let's assume we operate on arg1_val by default for numeric ops if targeting an instruction.
            return self.memory[addr].arg1_val
        elif mode == '@': # Indirect
            # Pointer is at (pc + val).
            ptr_addr = (pc + val) % self.memory_size
            ptr_val = self.memory[ptr_addr].arg1_val # Read the pointer
            target_addr = (ptr_addr + ptr_val) % self.memory_size
            return self.memory[target_addr].arg1_val
        return 0

    def get_address(self, mode, val, pc):
        if mode == '#':
            return None # Cannot write to immediate
        elif mode == '$':
            return (pc + val) % self.memory_size
        elif mode == '@':
            ptr_addr = (pc + val) % self.memory_size
            ptr_val = self.memory[ptr_addr].arg2_val # Convention: Pointers often stored in B-field (arg2)
            # Wait, sticking to one field is safer. Let's use arg2 (B-field) for pointers?
            # Redcode uses B-field for pointers usually.
            # Let's try to be consistent.
            # Let's say: Numeric values are in B-field (arg2).
            ptr_val = self.memory[ptr_addr].arg2_val
            return (ptr_addr + ptr_val) % self.memory_size
        return None

    def mutate(self, instruction):
        # Randomly change something
        new_instr = instruction.copy()
        r = random.random()
        if r < 0.2:
            # Change opcode
            new_instr.opcode = random.choice(["NOP", "MOV", "JMP", "JE", "CMP", "ADD", "SUB", "FORK"])
        elif r < 0.6:
            # Change value
            if random.random() < 0.5:
                new_instr.arg1_val += random.randint(-5, 5)
            else:
                new_instr.arg2_val += random.randint(-5, 5)
        else:
            # Change mode
            if random.random() < 0.5:
                new_instr.arg1_mode = random.choice(['#', '$', '@'])
            else:
                new_instr.arg2_mode = random.choice(['#', '$', '@'])
        return new_instr

    def execute_cycle(self):
        if not self.processes:
            return

        # Randomized scheduler
        proc_idx = random.randint(0, len(self.processes) - 1)
        pc = self.processes[proc_idx]

        instr = self.memory[pc]
        next_pc = (pc + 1) % self.memory_size

        # Decode
        op = instr.opcode

        try:
            if op == "NOP":
                pass

            elif op == "MOV":
                # MOV A, B -> Copy instruction at A to B
                # For MOV, we need addresses.
                src_addr = self.get_address(instr.arg1_mode, instr.arg1_val, pc)
                dst_addr = self.get_address(instr.arg2_mode, instr.arg2_val, pc)

                if src_addr is not None and dst_addr is not None:
                    to_copy = self.memory[src_addr].copy()

                    # Mutation
                    if random.random() < MUTATION_RATE:
                        to_copy = self.mutate(to_copy)

                    self.memory[dst_addr] = to_copy

                    # Mark ownership
                    # Identify species by the code at PC (the "gene" executing)
                    # Or just use the hash of the instruction being copied?
                    # Better: The species of the *actor* (the process).
                    # But processes are just PCs.
                    # Let's track "Species" by looking at the PC's code block?
                    # Simple proxy: The color of the PC's location propagates to the new location.
                    # But we don't have color at PC yet.

                    # Let's store a "species_hash" in the Instruction object or auxiliary array?
                    # Let's use auxiliary array `memory_owners`.
                    owner = self.memory_owners[pc]
                    self.memory_owners[dst_addr] = owner

            elif op == "JMP":
                # JMP A -> jump to address A
                target = self.get_address(instr.arg1_mode, instr.arg1_val, pc)
                if target is not None:
                    next_pc = target

            elif op == "JE":
                if self.is_equal_flag:
                    target = self.get_address(instr.arg1_mode, instr.arg1_val, pc)
                    if target is not None:
                        next_pc = target

            elif op == "CMP":
                # CMP A, B -> compare values
                # What values? The B-fields (arg2_val)?
                val_a = self.get_value_for_math(instr.arg1_mode, instr.arg1_val, pc)
                val_b = self.get_value_for_math(instr.arg2_mode, instr.arg2_val, pc)
                self.is_equal_flag = (val_a == val_b)

            elif op == "ADD":
                # ADD A, B -> Add value A to field B of instruction at B_addr
                val_a = self.get_value_for_math(instr.arg1_mode, instr.arg1_val, pc)
                dst_addr = self.get_address(instr.arg2_mode, instr.arg2_val, pc)
                if dst_addr is not None:
                    # We modify the arg2_val (B-field) of the target
                    self.memory[dst_addr].arg2_val += val_a

            elif op == "SUB":
                val_a = self.get_value_for_math(instr.arg1_mode, instr.arg1_val, pc)
                dst_addr = self.get_address(instr.arg2_mode, instr.arg2_val, pc)
                if dst_addr is not None:
                    self.memory[dst_addr].arg2_val -= val_a

            elif op == "FORK":
                # FORK A -> Spawn new process at A
                target = self.get_address(instr.arg1_mode, instr.arg1_val, pc)
                if target is not None:
                    self.add_process(target)
                    # Inherit owner
                    self.memory_owners[target] = self.memory_owners[pc]

        except Exception as e:
            # If anything goes wrong (invalid address, etc), the process might die
            # print(f"Error: {e}")
            self.processes.pop(proc_idx)
            return

        # Update PC
        self.processes[proc_idx] = next_pc

    def get_value_for_math(self, mode, val, pc):
        # Helper to get integer values for ADD/SUB/CMP
        # We will consistently use arg2_val (B-field) as the "data" field
        if mode == '#':
            return val

        addr = self.get_address(mode, val, pc)
        if addr is not None:
            return self.memory[addr].arg2_val
        return 0

    def load_program(self, program_code, start_address, species_name="Primordial"):
        # Load a list of Instructions into memory
        # Generate color/hash
        prog_hash = hashlib.md5(str([x.to_tuple() for x in program_code]).encode()).hexdigest()

        if prog_hash not in self.species_colors:
             self.species_colors[prog_hash] = (
                 random.randint(50, 255),
                 random.randint(50, 255),
                 random.randint(50, 255)
             )

        for i, instr in enumerate(program_code):
            addr = (start_address + i) % self.memory_size
            self.memory[addr] = instr.copy()
            self.memory_owners[addr] = prog_hash

        self.add_process(start_address)
