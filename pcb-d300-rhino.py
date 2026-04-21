# =============================================================================
# PCB-D300 Auto-Drilling System — Rhino 3D Assembly Model
# =============================================================================
# Description:
#   Gantry-style desktop CNC PCB drilling machine.
#   Work area 200x300mm, V-slot aluminum extrusion frame,
#   MGN linear rails, T8 lead screws, NEMA17 steppers,
#   PCB spindle with ER11 collet, MKS DLC32 controller.
#
# Coordinate system:
#   X = left-right (500mm frame width)
#   Y = front-back (400mm frame depth)
#   Z = up-down (vertical)
#   Origin (0,0,0) = front-left-bottom corner of the base plate.
#
# Layers:
#   A_Frame        — Green   — Aluminum extrusions, plates
#   B_Rails        — Orange  — Linear rails, blocks, lead screws, nuts
#   C_Motors       — Yellow  — NEMA17 stepper motors
#   D_Spindle      — Cyan    — Spindle body, collet, pressure foot
#   E_Electronics  — Purple  — Controller board, drivers, PSU
#   F_WorkArea     — White   — Sacrificial board, PCB, clamps
#
# Usage:
#   Open Rhino > _RunPythonScript > select this file
# =============================================================================

import rhinoscriptsyntax as rs
import Rhino
import System.Drawing.Color as Color

# ---------------------------------------------------------------------------
# Utility helpers
# ---------------------------------------------------------------------------

def make_box(corner, dx, dy, dz):
    """Create an axis-aligned box from a corner point and dimensions."""
    pts = [
        (corner[0],      corner[1],      corner[2]),
        (corner[0] + dx, corner[1],      corner[2]),
        (corner[0] + dx, corner[1] + dy, corner[2]),
        (corner[0],      corner[1] + dy, corner[2]),
        (corner[0],      corner[1],      corner[2] + dz),
        (corner[0] + dx, corner[1],      corner[2] + dz),
        (corner[0] + dx, corner[1] + dy, corner[2] + dz),
        (corner[0],      corner[1] + dy, corner[2] + dz),
    ]
    return rs.AddBox(pts)

def make_cylinder(base_center, radius, height):
    """Create a vertical cylinder (Z-up) from a base center point."""
    plane = rs.WorldXYPlane()
    plane = rs.MovePlane(plane, base_center)
    return rs.AddCylinder(plane, height, radius)

def make_cylinder_along_x(start, radius, length):
    """Create a cylinder aligned along the X-axis."""
    plane = rs.PlaneFromNormal(start, (1, 0, 0))
    return rs.AddCylinder(plane, length, radius)

def make_cylinder_along_y(start, radius, length):
    """Create a cylinder aligned along the Y-axis."""
    plane = rs.PlaneFromNormal(start, (0, 1, 0))
    return rs.AddCylinder(plane, length, radius)

def label(text, point, layer_name):
    """Place a text dot label at the given point on the given layer."""
    dot = rs.AddTextDot(text, point)
    rs.ObjectLayer(dot, layer_name)
    return dot

# ---------------------------------------------------------------------------
# Layer setup
# ---------------------------------------------------------------------------

rs.EnableRedraw(False)

layers = {
    "A_Frame":       Color.FromArgb(0, 180, 0),       # Green
    "B_Rails":       Color.FromArgb(255, 140, 0),      # Orange
    "C_Motors":      Color.FromArgb(230, 210, 0),      # Yellow
    "D_Spindle":     Color.FromArgb(0, 200, 220),      # Cyan
    "E_Electronics": Color.FromArgb(160, 60, 220),     # Purple
    "F_WorkArea":    Color.FromArgb(240, 240, 240),    # White
}

for name, color in layers.items():
    if not rs.IsLayer(name):
        rs.AddLayer(name, color)
    else:
        rs.LayerColor(name, color)

# ---------------------------------------------------------------------------
# Dimensions / positions constants
# ---------------------------------------------------------------------------

# Base plate
BASE_W = 500.0   # X
BASE_D = 400.0   # Y
BASE_H = 10.0    # Z

# V-slot 2040 cross section
VS_W = 20.0
VS_H = 40.0

# X beams sit on top of the base plate, along X at Y=0 and Y=380 (inset 10)
X_BEAM_LEN = BASE_W                     # 500mm
X_BEAM_Y_FRONT = 10.0
X_BEAM_Y_BACK  = BASE_D - 10.0 - VS_W  # 370

# Z height of upper X beams (top rail level)
X_BEAM_Z_BOT = BASE_H                   # 10 (on base)
X_BEAM_Z_TOP = 340.0                    # upper beam

# Gantry bridge (Y beams) — two beams spanning between X beams
# Nominal gantry position along X (center of travel)
GANTRY_X = 250.0   # center of travel, will move later if needed
Y_BEAM_LEN = BASE_D - 2 * 10.0 - VS_W  # ~360 inner span
Y_BEAM_Z   = 120.0 + BASE_H             # 130mm above floor

# Z beam (vertical on gantry carriage)
Z_BEAM_LEN = 200.0

# Gantry side plates
GSP_W = 8.0
GSP_H = 120.0
GSP_D = 80.0

# Z carriage plate
ZCP = 80.0   # square
ZCP_T = 6.0

# Linear rails
MGN12_W = 12.0
MGN12_H = 8.0

MGN9_W = 9.0
MGN9_H = 8.0

# Rail block sizes
BLK12_L = 27.0
BLK12_W = 20.0
BLK12_H = 10.0

BLK9_L = 20.0
BLK9_W = 15.0
BLK9_H = 8.0

# Lead screw
LS_DIA = 8.0
AB_NUT_DIA = 14.0
AB_NUT_LEN = 18.0

# Motors NEMA17
NEMA_XY = 42.0
NEMA_XY_L = 40.0
NEMA_Z = 42.0
NEMA_Z_L = 34.0

# Spindle
SP_DIA = 40.0
SP_LEN = 120.0
ER_DIA = 16.0
ER_LEN = 20.0
PF_OD = 30.0
PF_ID = 18.0
PF_LEN = 10.0

# Electronics
MKS_W = 80.0
MKS_D = 60.0
MKS_H = 15.0

TMC_W = 15.0
TMC_D = 20.0
TMC_H = 10.0

PSU_W = 100.0
PSU_D = 60.0
PSU_H = 40.0

# Work area
MDF_W = 300.0   # along X
MDF_D = 200.0   # along Y
MDF_H = 5.0

PCB_W = 160.0
PCB_D = 100.0
PCB_H = 1.6

# =========================================================================
# A. FRAME
# =========================================================================
current_layer = "A_Frame"

# --- Base plate ---
base = make_box((0, 0, 0), BASE_W, BASE_D, BASE_H)
rs.ObjectLayer(base, current_layer)
label("Base Plate 400x500x10", (BASE_W / 2, BASE_D / 2, BASE_H + 2), current_layer)

# --- X-axis beams (lower pair, on base, running along X) ---
# Front lower X beam  (20 wide along Y, 40 tall along Z)
x_beam_fl = make_box((0, X_BEAM_Y_FRONT, X_BEAM_Z_BOT), X_BEAM_LEN, VS_W, VS_H)
rs.ObjectLayer(x_beam_fl, current_layer)

# Back lower X beam
x_beam_bl = make_box((0, X_BEAM_Y_BACK, X_BEAM_Z_BOT), X_BEAM_LEN, VS_W, VS_H)
rs.ObjectLayer(x_beam_bl, current_layer)

label("X-Beam (lower front)", (X_BEAM_LEN / 2, X_BEAM_Y_FRONT + VS_W / 2, X_BEAM_Z_BOT + VS_H + 3), current_layer)
label("X-Beam (lower back)", (X_BEAM_LEN / 2, X_BEAM_Y_BACK + VS_W / 2, X_BEAM_Z_BOT + VS_H + 3), current_layer)

# --- X-axis beams (upper pair, at Z=340) ---
x_beam_fu = make_box((0, X_BEAM_Y_FRONT, X_BEAM_Z_TOP), X_BEAM_LEN, VS_W, VS_H)
rs.ObjectLayer(x_beam_fu, current_layer)

x_beam_bu = make_box((0, X_BEAM_Y_BACK, X_BEAM_Z_TOP), X_BEAM_LEN, VS_W, VS_H)
rs.ObjectLayer(x_beam_bu, current_layer)

label("X-Beam (upper front)", (X_BEAM_LEN / 2, X_BEAM_Y_FRONT + VS_W / 2, X_BEAM_Z_TOP + VS_H + 3), current_layer)
label("X-Beam (upper back)", (X_BEAM_LEN / 2, X_BEAM_Y_BACK + VS_W / 2, X_BEAM_Z_TOP + VS_H + 3), current_layer)

# --- Gantry side plates (connect Y beams to X beam carriages, vertical) ---
# Left side plate  (at front X beam area)
gsp_x = GANTRY_X - GSP_W / 2
gsp_z = X_BEAM_Z_BOT + VS_H   # sits on top of lower beam

gsp_front = make_box((gsp_x, X_BEAM_Y_FRONT, gsp_z), GSP_W, GSP_D, GSP_H)
rs.ObjectLayer(gsp_front, current_layer)

# Right side plate (at back X beam area)
gsp_back = make_box((gsp_x, X_BEAM_Y_BACK - GSP_D + VS_W, gsp_z), GSP_W, GSP_D, GSP_H)
rs.ObjectLayer(gsp_back, current_layer)

label("Gantry Side Plate (front)", (gsp_x + GSP_W / 2, X_BEAM_Y_FRONT + GSP_D / 2, gsp_z + GSP_H + 3), current_layer)
label("Gantry Side Plate (back)", (gsp_x + GSP_W / 2, X_BEAM_Y_BACK - GSP_D / 2 + VS_W, gsp_z + GSP_H + 3), current_layer)

# --- Y-axis beams (gantry bridge, running along Y, connecting side plates) ---
# Two Y beams at heights: lower and upper on the side plates
y_beam_span = X_BEAM_Y_BACK - X_BEAM_Y_FRONT  # distance between inner edges
y_beam_start_y = X_BEAM_Y_FRONT + VS_W         # 30
y_beam_end_y   = X_BEAM_Y_BACK                 # 370
y_beam_actual  = y_beam_end_y - y_beam_start_y  # 340

y_beam_z_low = Y_BEAM_Z                         # 130
y_beam_z_hi  = Y_BEAM_Z + 60                    # 190 (second beam 60mm above)

# Lower Y beam
y_beam_l = make_box((GANTRY_X - VS_W / 2, y_beam_start_y, y_beam_z_low), VS_W, y_beam_actual, VS_H)
rs.ObjectLayer(y_beam_l, current_layer)

# Upper Y beam
y_beam_u = make_box((GANTRY_X - VS_W / 2, y_beam_start_y, y_beam_z_hi), VS_W, y_beam_actual, VS_H)
rs.ObjectLayer(y_beam_u, current_layer)

label("Y-Beam (gantry lower)", (GANTRY_X, BASE_D / 2, y_beam_z_low + VS_H + 3), current_layer)
label("Y-Beam (gantry upper)", (GANTRY_X, BASE_D / 2, y_beam_z_hi + VS_H + 3), current_layer)

# --- Z-axis beam (vertical, on gantry carriage, center of Y travel) ---
z_beam_y = BASE_D / 2 - VS_W / 2   # centered in Y
z_beam_z = y_beam_z_low             # starts at lower Y beam height

z_beam = make_box((GANTRY_X + VS_W / 2 + 5, z_beam_y, z_beam_z), VS_W, VS_H, Z_BEAM_LEN)
rs.ObjectLayer(z_beam, current_layer)

label("Z-Beam (vertical)", (GANTRY_X + VS_W / 2 + 5 + VS_W / 2, z_beam_y + VS_H / 2, z_beam_z + Z_BEAM_LEN + 5), current_layer)

# --- Z-axis carriage plate ---
zcp_x = GANTRY_X + VS_W / 2 + 5 + VS_W  # right face of Z beam
zcp_y = z_beam_y + VS_H / 2 - ZCP / 2
zcp_z = z_beam_z + Z_BEAM_LEN / 2 - ZCP / 2

z_carriage = make_box((zcp_x, zcp_y, zcp_z), ZCP_T, ZCP, ZCP)
rs.ObjectLayer(z_carriage, current_layer)
label("Z Carriage Plate", (zcp_x + ZCP_T + 3, zcp_y + ZCP / 2, zcp_z + ZCP / 2), current_layer)

# =========================================================================
# B. LINEAR RAILS + LEAD SCREWS
# =========================================================================
current_layer = "B_Rails"

# --- X-axis rails (on lower X beams, running along X, 300mm long) ---
x_rail_len = 300.0
x_rail_offset_x = (X_BEAM_LEN - x_rail_len) / 2   # centered along X = 100

# Front X rail (on top of front lower beam)
xr_front_x = x_rail_offset_x
xr_front_y = X_BEAM_Y_FRONT + VS_W / 2 - MGN12_W / 2
xr_front_z = X_BEAM_Z_BOT + VS_H  # on top of beam

xr_f = make_box((xr_front_x, xr_front_y, xr_front_z), x_rail_len, MGN12_W, MGN12_H)
rs.ObjectLayer(xr_f, current_layer)

# Back X rail
xr_back_y = X_BEAM_Y_BACK + VS_W / 2 - MGN12_W / 2
xr_b = make_box((xr_front_x, xr_back_y, xr_front_z), x_rail_len, MGN12_W, MGN12_H)
rs.ObjectLayer(xr_b, current_layer)

label("MGN12H X-Rail (front)", (xr_front_x + x_rail_len / 2, xr_front_y, xr_front_z + MGN12_H + 3), current_layer)
label("MGN12H X-Rail (back)", (xr_front_x + x_rail_len / 2, xr_back_y + MGN12_W, xr_front_z + MGN12_H + 3), current_layer)

# X rail blocks (at gantry X position)
blk_x_center = GANTRY_X - BLK12_L / 2

# Front block
xblk_f = make_box((blk_x_center, xr_front_y - (BLK12_W - MGN12_W) / 2, xr_front_z + MGN12_H), BLK12_L, BLK12_W, BLK12_H)
rs.ObjectLayer(xblk_f, current_layer)

# Back block
xblk_b = make_box((blk_x_center, xr_back_y - (BLK12_W - MGN12_W) / 2, xr_front_z + MGN12_H), BLK12_L, BLK12_W, BLK12_H)
rs.ObjectLayer(xblk_b, current_layer)

# --- Y-axis rails (on Y gantry beams, running along Y, 200mm long) ---
y_rail_len = 200.0
y_rail_offset_y = y_beam_start_y + (y_beam_actual - y_rail_len) / 2  # centered

# Y rail on lower Y beam (front face)
yr_x = GANTRY_X - VS_W / 2 - MGN12_H   # on front face of Y beam
yr_y = y_rail_offset_y
yr_z = y_beam_z_low + VS_H / 2 - MGN12_W / 2

yr_l = make_box((yr_x, yr_y, yr_z), MGN12_H, y_rail_len, MGN12_W)
rs.ObjectLayer(yr_l, current_layer)

label("MGN12H Y-Rail", (yr_x - 3, yr_y + y_rail_len / 2, yr_z + MGN12_W + 3), current_layer)

# Y rail block (at center of Y travel)
yblk_y = BASE_D / 2 - BLK12_L / 2
yblk_z = yr_z - (BLK12_W - MGN12_W) / 2
yblk = make_box((yr_x - BLK12_H, yblk_y, yblk_z), BLK12_H, BLK12_L, BLK12_W)
rs.ObjectLayer(yblk, current_layer)

# --- Z-axis rail (on Z beam, vertical, 100mm long) ---
z_rail_len = 100.0
z_rail_offset_z = z_beam_z + (Z_BEAM_LEN - z_rail_len) / 2

zr_x = GANTRY_X + VS_W / 2 + 5 + VS_W   # right face of Z beam
zr_y = z_beam_y + VS_H / 2 - MGN9_W / 2
zr_z = z_rail_offset_z

zr = make_box((zr_x, zr_y, zr_z), MGN9_H, MGN9_W, z_rail_len)
rs.ObjectLayer(zr, current_layer)
label("MGN9H Z-Rail", (zr_x + MGN9_H + 3, zr_y + MGN9_W / 2, zr_z + z_rail_len / 2), current_layer)

# Z rail block
zblk_z = z_beam_z + Z_BEAM_LEN / 2 - BLK9_L / 2
zblk = make_box((zr_x + MGN9_H, zr_y - (BLK9_W - MGN9_W) / 2, zblk_z), BLK9_H, BLK9_W, BLK9_L)
rs.ObjectLayer(zblk, current_layer)

# --- Lead Screws ---
# T8 X-axis lead screw (300mm, running along X between lower beams, front side)
ls_x_start = x_rail_offset_x
ls_x_z = X_BEAM_Z_BOT + VS_H + MGN12_H + BLK12_H + 10  # above rail block
ls_x_y = X_BEAM_Y_FRONT + VS_W + 15                      # just inside front beam

plane_x = rs.PlaneFromNormal((ls_x_start, ls_x_y, ls_x_z), (1, 0, 0))
ls_x = rs.AddCylinder(plane_x, x_rail_len, LS_DIA / 2)
rs.ObjectLayer(ls_x, current_layer)
label("T8 X Lead Screw", (ls_x_start + x_rail_len / 2, ls_x_y, ls_x_z + 8), current_layer)

# X anti-backlash nut
plane_xn = rs.PlaneFromNormal((GANTRY_X - AB_NUT_LEN / 2, ls_x_y, ls_x_z), (1, 0, 0))
ls_x_nut = rs.AddCylinder(plane_xn, AB_NUT_LEN, AB_NUT_DIA / 2)
rs.ObjectLayer(ls_x_nut, current_layer)

# T8 Y-axis lead screw (200mm, running along Y on gantry)
ls_y_len = 200.0
ls_y_x = GANTRY_X
ls_y_z = y_beam_z_low + VS_H / 2
ls_y_start = y_rail_offset_y

plane_y = rs.PlaneFromNormal((ls_y_x, ls_y_start, ls_y_z), (0, 1, 0))
ls_y = rs.AddCylinder(plane_y, ls_y_len, LS_DIA / 2)
rs.ObjectLayer(ls_y, current_layer)
label("T8 Y Lead Screw", (ls_y_x + 8, ls_y_start + ls_y_len / 2, ls_y_z), current_layer)

# Y anti-backlash nut
plane_yn = rs.PlaneFromNormal((ls_y_x, BASE_D / 2 - AB_NUT_LEN / 2, ls_y_z), (0, 1, 0))
ls_y_nut = rs.AddCylinder(plane_yn, AB_NUT_LEN, AB_NUT_DIA / 2)
rs.ObjectLayer(ls_y_nut, current_layer)

# T8 Z-axis lead screw (80mm, vertical on Z beam)
ls_z_len = 80.0
ls_z_x = GANTRY_X + VS_W / 2 + 5 + VS_W / 2   # center of Z beam
ls_z_y = z_beam_y + VS_H / 2
ls_z_start = z_beam_z + (Z_BEAM_LEN - ls_z_len) / 2

ls_z = make_cylinder((ls_z_x, ls_z_y, ls_z_start), LS_DIA / 2, ls_z_len)
rs.ObjectLayer(ls_z, current_layer)
label("T8 Z Lead Screw", (ls_z_x + 8, ls_z_y, ls_z_start + ls_z_len / 2), current_layer)

# Z anti-backlash nut
ls_z_nut = make_cylinder((ls_z_x, ls_z_y, z_beam_z + Z_BEAM_LEN / 2 - AB_NUT_LEN / 2), AB_NUT_DIA / 2, AB_NUT_LEN)
rs.ObjectLayer(ls_z_nut, current_layer)

# =========================================================================
# C. MOTORS
# =========================================================================
current_layer = "C_Motors"

# NEMA17 X motor (at the start end of X lead screw)
mx_x = ls_x_start - NEMA_XY_L
mx_y = ls_x_y - NEMA_XY / 2
mx_z = ls_x_z - NEMA_XY / 2

motor_x = make_box((mx_x, mx_y, mx_z), NEMA_XY_L, NEMA_XY, NEMA_XY)
rs.ObjectLayer(motor_x, current_layer)
label("NEMA17 X Motor", (mx_x - 5, mx_y + NEMA_XY / 2, mx_z + NEMA_XY / 2), current_layer)

# Motor shaft (small cylinder)
plane_mxs = rs.PlaneFromNormal((mx_x + NEMA_XY_L, ls_x_y, ls_x_z), (1, 0, 0))
mx_shaft = rs.AddCylinder(plane_mxs, 20, 2.5)
rs.ObjectLayer(mx_shaft, current_layer)

# NEMA17 Y motor (at the start end of Y lead screw)
my_x = ls_y_x - NEMA_XY / 2
my_y = ls_y_start - NEMA_XY_L
my_z = ls_y_z - NEMA_XY / 2

motor_y = make_box((my_x, my_y, my_z), NEMA_XY, NEMA_XY_L, NEMA_XY)
rs.ObjectLayer(motor_y, current_layer)
label("NEMA17 Y Motor", (my_x + NEMA_XY / 2, my_y - 5, my_z + NEMA_XY / 2), current_layer)

# Motor shaft
plane_mys = rs.PlaneFromNormal((ls_y_x, my_y + NEMA_XY_L, ls_y_z), (0, 1, 0))
my_shaft = rs.AddCylinder(plane_mys, 20, 2.5)
rs.ObjectLayer(my_shaft, current_layer)

# NEMA17 Z motor (at top of Z lead screw, smaller body)
mz_x = ls_z_x - NEMA_Z / 2
mz_y = ls_z_y - NEMA_Z / 2
mz_z = z_beam_z + Z_BEAM_LEN  # on top of Z beam

motor_z = make_box((mz_x, mz_y, mz_z), NEMA_Z, NEMA_Z, NEMA_Z_L)
rs.ObjectLayer(motor_z, current_layer)
label("NEMA17 Z Motor", (mz_x + NEMA_Z / 2, mz_y - 5, mz_z + NEMA_Z_L / 2), current_layer)

# Motor shaft (downward into Z beam)
mz_shaft = make_cylinder((ls_z_x, ls_z_y, mz_z - 20), 2.5, 20)
rs.ObjectLayer(mz_shaft, current_layer)

# =========================================================================
# D. SPINDLE
# =========================================================================
current_layer = "D_Spindle"

# Spindle body — mounted on Z carriage plate, pointing downward
sp_x = zcp_x + ZCP_T + 5        # offset from carriage plate
sp_y = zcp_y + ZCP / 2          # centered on carriage
sp_z_top = zcp_z + ZCP / 2 + SP_LEN / 2   # top of spindle

# Spindle body (vertical cylinder, going downward)
sp_base_z = sp_z_top - SP_LEN
spindle_body = make_cylinder((sp_x, sp_y, sp_base_z), SP_DIA / 2, SP_LEN)
rs.ObjectLayer(spindle_body, current_layer)
label("Spindle (dia40 x 120)", (sp_x + SP_DIA / 2 + 5, sp_y, sp_base_z + SP_LEN / 2), current_layer)

# ER11 collet (below spindle)
er_z = sp_base_z - ER_LEN
er_collet = make_cylinder((sp_x, sp_y, er_z), ER_DIA / 2, ER_LEN)
rs.ObjectLayer(er_collet, current_layer)
label("ER11 Collet", (sp_x + ER_DIA / 2 + 3, sp_y, er_z + ER_LEN / 2), current_layer)

# Pressure foot (ring around spindle tip)
pf_z = er_z - PF_LEN
# Outer cylinder
pf_outer = make_cylinder((sp_x, sp_y, pf_z), PF_OD / 2, PF_LEN)
rs.ObjectLayer(pf_outer, current_layer)
# Inner hole (for visual, create a smaller cylinder — in Rhino this is just placed)
pf_inner = make_cylinder((sp_x, sp_y, pf_z - 0.1), PF_ID / 2, PF_LEN + 0.2)
rs.ObjectLayer(pf_inner, current_layer)
label("Pressure Foot", (sp_x + PF_OD / 2 + 3, sp_y, pf_z + PF_LEN / 2), current_layer)

# Drill bit (thin cylinder below collet)
bit_z = er_z - 25
drill_bit = make_cylinder((sp_x, sp_y, bit_z), 0.5, 25)
rs.ObjectLayer(drill_bit, current_layer)

# =========================================================================
# E. ELECTRONICS
# =========================================================================
current_layer = "E_Electronics"

# MKS DLC32 board — at back of machine, below upper X beam
mks_x = BASE_W - MKS_W - 30
mks_y = X_BEAM_Y_BACK + VS_W + 5     # behind back beam
mks_z = BASE_H + 20

mks_board = make_box((mks_x, mks_y, mks_z), MKS_W, MKS_D, MKS_H)
rs.ObjectLayer(mks_board, current_layer)
label("MKS DLC32", (mks_x + MKS_W / 2, mks_y + MKS_D / 2, mks_z + MKS_H + 5), current_layer)

# TMC2209 drivers (3 small boxes on the board)
for i in range(3):
    tmc_x = mks_x + 10 + i * (TMC_W + 8)
    tmc_y = mks_y + 15
    tmc_z = mks_z + MKS_H
    tmc = make_box((tmc_x, tmc_y, tmc_z), TMC_W, TMC_D, TMC_H)
    rs.ObjectLayer(tmc, current_layer)

label("TMC2209 x3", (mks_x + MKS_W / 2, mks_y + 15 + TMC_D / 2, mks_z + MKS_H + TMC_H + 5), current_layer)

# 24V PSU — next to the base, on the left side
psu_x = -PSU_W - 20        # outside the base to the left
psu_y = BASE_D / 2 - PSU_D / 2
psu_z = 0

psu = make_box((psu_x, psu_y, psu_z), PSU_W, PSU_D, PSU_H)
rs.ObjectLayer(psu, current_layer)
label("24V PSU", (psu_x + PSU_W / 2, psu_y + PSU_D / 2, psu_z + PSU_H + 5), current_layer)

# =========================================================================
# F. WORK AREA
# =========================================================================
current_layer = "F_WorkArea"

# MDF sacrificial board — centered on base plate
mdf_x = (BASE_W - MDF_W) / 2   # 100
mdf_y = (BASE_D - MDF_D) / 2   # 100
mdf_z = BASE_H                  # on top of base plate

mdf = make_box((mdf_x, mdf_y, mdf_z), MDF_W, MDF_D, MDF_H)
rs.ObjectLayer(mdf, current_layer)
label("MDF Sacrificial Board 300x200x5", (mdf_x + MDF_W / 2, mdf_y + MDF_D / 2, mdf_z + MDF_H + 3), current_layer)

# PCB sample — centered on MDF
pcb_x = mdf_x + (MDF_W - PCB_W) / 2   # centered
pcb_y = mdf_y + (MDF_D - PCB_D) / 2
pcb_z = mdf_z + MDF_H                  # on top of MDF

pcb = make_box((pcb_x, pcb_y, pcb_z), PCB_W, PCB_D, PCB_H)
rs.ObjectLayer(pcb, current_layer)

# Color the PCB green
rs.ObjectColor(pcb, Color.FromArgb(0, 140, 60))
label("PCB 160x100x1.6", (pcb_x + PCB_W / 2, pcb_y + PCB_D / 2, pcb_z + PCB_H + 3), current_layer)

# Clamp bars — L-shaped simplified as two boxes per clamp along long edges
clamp_h = 12.0
clamp_w = 15.0
clamp_foot = 20.0
clamp_foot_h = 5.0

# Left clamp (along -X side of MDF)
cl_x = mdf_x - clamp_w
cl_y = mdf_y + 20
cl_len = MDF_D - 40

# Vertical part of L
clamp_l_vert = make_box((cl_x, cl_y, mdf_z), clamp_w, cl_len, clamp_h)
rs.ObjectLayer(clamp_l_vert, current_layer)
# Foot part of L (horizontal, presses on PCB/MDF edge)
clamp_l_foot = make_box((cl_x + clamp_w, cl_y, mdf_z), clamp_foot, cl_len, clamp_foot_h)
rs.ObjectLayer(clamp_l_foot, current_layer)

# Right clamp
cr_x = mdf_x + MDF_W
clamp_r_vert = make_box((cr_x, cl_y, mdf_z), clamp_w, cl_len, clamp_h)
rs.ObjectLayer(clamp_r_vert, current_layer)
clamp_r_foot = make_box((cr_x - clamp_foot, cl_y, mdf_z), clamp_foot, cl_len, clamp_foot_h)
rs.ObjectLayer(clamp_r_foot, current_layer)

label("Clamp Bar (L)", (cl_x - 3, cl_y + cl_len / 2, clamp_h + mdf_z + 3), current_layer)
label("Clamp Bar (R)", (cr_x + clamp_w + 3, cl_y + cl_len / 2, clamp_h + mdf_z + 3), current_layer)

# =========================================================================
# Final — enable redraw and zoom to fit
# =========================================================================
rs.EnableRedraw(True)
rs.ZoomExtents()

print("=== PCB-D300 Auto-Drilling System — model generated ===")
print("Layers: A_Frame, B_Rails, C_Motors, D_Spindle, E_Electronics, F_WorkArea")
print("Total work area: 200 x 300 mm")
print("Frame envelope:  500 x 400 x ~380 mm")
