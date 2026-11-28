
import torch
import matplotlib.pyplot as plt

# --------------------------------------------------
# 1. Physical and numerical parameters
# --------------------------------------------------

g = 9.81              # Gravitational acceleration (m/s^2)
n = 0.03              # Manning roughness coefficient
dx = 5.0              # Cell length (m)
dy = 1.0              # Cell width (m)
dt = 0.1              # Timestep (s)
simulation_time = 10.0

num_steps = round(simulation_time / dt)

# --------------------------------------------------
# 2. Initial hydraulic conditions
# --------------------------------------------------

# Cell-centered water depths (m)
h = torch.tensor([0.30, 0.10], dtype=torch.float64)

# Bed elevations (m)
z = torch.tensor([0.0, 0.0], dtype=torch.float64)

# Face discharges (m^2/s)
# [left boundary, internal face, right boundary]
q = torch.zeros(3, dtype=torch.float64)

initial_volume = (h.sum() * dx * dy).item()

times = [0.0]
depth_history = [h.clone()]
volume_history = [initial_volume]

# --------------------------------------------------
# 3. Numerical time-stepping loop
# --------------------------------------------------

for step in range(num_steps):

    # Water surface elevations
    eta = z + h

    # Effective flow depth at the internal face
    h_face = torch.clamp(
        torch.maximum(eta[:-1], eta[1:])
        - torch.maximum(z[:-1], z[1:]),
        min=0.0
    )

    # Water surface gradient
    slope = (eta[1:] - eta[:-1]) / dx

    # Previous discharge at the internal face
    q_old = q[1:-1]

    # Semi-implicit Manning friction denominator
    denominator = (
        1.0
        + g * n**2 * dt * torch.abs(q_old)
        / torch.clamp(h_face, min=1e-9).pow(7.0 / 3.0)
    )

    # Local-inertial discharge update
    q_internal = torch.where(
        h_face > 0,
        (q_old - g * h_face * dt * slope) / denominator,
        torch.zeros_like(q_old)
    )

    # Closed boundaries: zero flow at both ends
    zero = torch.zeros(1, dtype=torch.float64)
    q_next = torch.cat([zero, q_internal, zero])

    # Continuity equation: update cell water depths
    h_next = h - (dt / dx) * (q_next[1:] - q_next[:-1])

    # Flag negative depths rather than silently clipping
    if torch.any(h_next < -1e-12):
        raise RuntimeError(f"Negative depth at step {step}")

    # Advance the simulation
    h = h_next
    q = q_next

    # Record results
    times.append((step + 1) * dt)
    depth_history.append(h.clone())
    volume_history.append((h.sum() * dx * dy).item())

# --------------------------------------------------
# 4. Numerical conservation check
# --------------------------------------------------

depth_history = torch.stack(depth_history)

mass_error = max(
    abs(volume - initial_volume)
    for volume in volume_history
)

print(f"Initial volume: {initial_volume:.8f} m^3")
print(f"Final volume:   {volume_history[-1]:.8f} m^3")
print(f"Maximum volume error: {mass_error:.3e} m^3")
print(f"Final depths: {depth_history[-1].tolist()}")

# --------------------------------------------------
# 5. Plot water depths over time
# --------------------------------------------------

plt.figure(figsize=(9, 5))

plt.plot(times, depth_history[:, 0].numpy(),
         label="Cell A")
plt.plot(times, depth_history[:, 1].numpy(),
         label="Cell B")

plt.xlabel("Time (s)")
plt.ylabel("Water depth (m)")
plt.title("Two-Cell Local-Inertial Hydraulic Simulation")
plt.legend()
plt.grid(True)
plt.tight_layout()
plt.show()
