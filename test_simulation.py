import unittest
import simulation
from simulation import VCPU, Instruction

class TestSimulation(unittest.TestCase):
    def setUp(self):
        # Disable mutation for deterministic testing
        simulation.MUTATION_RATE = 0

    def test_vcpu_basic(self):
        vcpu = VCPU(memory_size=100)
        # Test ADD
        # 0: NOP #0, #10
        # 1: ADD #5, -1
        vcpu.memory[0] = Instruction("NOP", "#", 0, "#", 10)
        vcpu.memory[1] = Instruction("ADD", "#", 5, "$", -1)
        vcpu.add_process(1)

        vcpu.execute_cycle()

        self.assertEqual(vcpu.memory[0].arg2_val, 15)

    def test_replicator(self):
        MEM_SIZE = 1000
        vcpu = VCPU(memory_size=MEM_SIZE)

        # Replicator Code (Len 11)
        # 0. NOP #0, #0   (Src)
        # 1. NOP #0, #10  (Dst) - Adjusted to 10 so it points to Line 11 (Start + 11) relative to Line 1
        # 2. MOV @-2, @-1
        # 3. ADD #1, -3
        # 4. ADD #1, -3
        # 5. CMP -5, #11
        # 6. JE 2
        # 7. JMP -5
        # 8. SUB #11, -8 (Reset Src)
        # 9. FORK $2
        # 10. JMP -10

        prog = [
            Instruction("NOP", "#", 0, "#", 0),
            Instruction("NOP", "#", 0, "#", 10),
            Instruction("MOV", "@", -2, "@", -1),
            Instruction("ADD", "#", 1, "$", -3),
            Instruction("ADD", "#", 1, "$", -3),
            Instruction("CMP", "$", -5, "#", 11),
            Instruction("JE", "$", 2),
            Instruction("JMP", "$", -5),
            Instruction("SUB", "#", 11, "$", -8),
            Instruction("FORK", "$", 2),
            Instruction("JMP", "$", -10)
        ]

        start_addr = 0
        vcpu.load_program(prog, start_addr, "Replicator")

        # Run enough cycles for one replication
        for _ in range(200):
            vcpu.execute_cycle()

        # Check if code exists at address 11
        # Original code at 0..10.
        # Copy at 11..21.
        # memory[11] should be NOP (Src Ptr of child)
        # memory[13] should be MOV (Child code)

        print(f"Mem[11]: {vcpu.memory[11]}")
        print(f"Mem[13]: {vcpu.memory[13]}")

        self.assertEqual(vcpu.memory[11].opcode, "NOP")
        self.assertEqual(vcpu.memory[13].opcode, "MOV")

        # Check if process was forked (should have at least 2 processes now)
        self.assertGreaterEqual(len(vcpu.processes), 2)

        # Verify Child process is running
        # One process should be > 11.
        child_process_exists = any(p >= 11 for p in vcpu.processes)
        self.assertTrue(child_process_exists)

if __name__ == '__main__':
    unittest.main()
