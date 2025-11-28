import streamlit as st
import random
import time
import numpy as np
from simulation import VCPU, Instruction, MEMORY_SIZE, MUTATION_RATE
from PIL import Image

st.set_page_config(layout="wide", page_title="Digital Progenote")

# Constants
GRID_WIDTH = 64
GRID_HEIGHT = 64
MEM_SIZE = GRID_WIDTH * GRID_HEIGHT

# Initialize Session State
if "vcpu" not in st.session_state:
    st.session_state.vcpu = VCPU(memory_size=MEM_SIZE)
if "running" not in st.session_state:
    st.session_state.running = False
if "speed" not in st.session_state:
    st.session_state.speed = 100

def reset_simulation():
    st.session_state.vcpu = VCPU(memory_size=MEM_SIZE)
    st.session_state.running = False

def seed_replicator():
    # The Minimal Replicator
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
    st.session_state.vcpu.load_program(prog, MEM_SIZE // 2 - 5, "Replicator")

def step_simulation():
    for _ in range(st.session_state.speed):
        st.session_state.vcpu.execute_cycle()

# Sidebar Controls
st.sidebar.title("Controls")

if st.sidebar.button("Reset Simulation"):
    reset_simulation()

if st.sidebar.button("Seed Replicator"):
    seed_replicator()

if st.sidebar.button("Inject Random Code"):
    for _ in range(50):
        addr = random.randint(0, MEM_SIZE-1)
        st.session_state.vcpu.memory[addr] = Instruction(random.choice(["MOV", "JMP", "ADD"]))
        st.session_state.vcpu.memory_owners[addr] = "Random"

start_stop = st.sidebar.button("Start/Stop")
if start_stop:
    st.session_state.running = not st.session_state.running

st.session_state.speed = st.sidebar.slider("Speed (Cycles per frame)", 1, 1000, 100)
st.sidebar.markdown(f"**Processes:** {len(st.session_state.vcpu.processes)}")

# Main Display
st.title("Digital Progenote Simulator")
st.markdown("""
This simulator creates a 'primordial soup' where code evolves.
- **Black**: Empty memory (NOP)
- **Colored**: Memory owned by a replicating species.
""")

# Visualization
# Create an image buffer
img_data = np.zeros((GRID_HEIGHT, GRID_WIDTH, 3), dtype=np.uint8)

vcpu = st.session_state.vcpu

# We iterate through memory and color based on owner
# This is slow in pure Python for 4096 cells, but okay for a demo.
# Optimization: Update only changed cells? No, we redraw.
# Vectorization is hard because colors are in a dict.

# Pre-calculate colors array (default black)
colors = np.zeros((MEM_SIZE, 3), dtype=np.uint8)

# Map owners to indices
owners = vcpu.memory_owners
# We need to map hash strings to RGB.
# vcpu.species_colors is a dict {hash: (r,g,b)}

for i in range(MEM_SIZE):
    owner = owners[i]
    if owner:
        if owner not in vcpu.species_colors:
            # Should create if missing (e.g. random injection or mutation creates new species)
             vcpu.species_colors[owner] = (
                 random.randint(50, 255),
                 random.randint(50, 255),
                 random.randint(50, 255)
             )
        colors[i] = vcpu.species_colors[owner]
    else:
        colors[i] = (0, 0, 0)

# Reshape to grid
img_data = colors.reshape((GRID_HEIGHT, GRID_WIDTH, 3))

# Display
image = Image.fromarray(img_data)
st.image(image, caption="Memory Grid", use_container_width=True) # use_column_width deprecated

# Auto-run logic
if st.session_state.running:
    step_simulation()
    time.sleep(0.01) # Small delay to prevent UI lockup
    st.rerun()

# Information
st.subheader("Population Stats")
species_counts = {}
for owner in owners:
    if owner:
        species_counts[owner] = species_counts.get(owner, 0) + 1

if species_counts:
    st.write(f"Total Occupied Cells: {sum(species_counts.values())}")
    st.write(f"Unique Species: {len(species_counts)}")
else:
    st.write("The Void is empty.")
