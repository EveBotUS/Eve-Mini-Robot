"""RobStride interface data (from vendor outline drawings + measured from vendor STEP models).
RS local frame: actuator axis = Z through origin.
  b      : +1 -> body extends toward +Z from the output face; -1 -> toward -Z
  z_out  : Z of the output (rotating) face
  df     : depth of the housing mounting flange face behind the output face (toward body), mm
  r_disc : outer radius of the rotating output face
  spigot : (r_in, r_out) of a stationary locating spigot that stands proud of the flange by df (or None)
  center_r: radius of central recess on the output face (adapter gets a clearance bore)
  out    : output screw pattern (thread, PCD, count, first angle deg in RS XY)
  pins   : output dowel pattern (dia, PCD, count, first angle, kind) kind='pin' => pins protrude from RS by 'protrude'
  flange : housing flange screw pattern (thread, PCD, count, first angle)
  rear   : rear cover tapped pattern (thread, PCD, count, first angle)   (for rear-support brackets)
  depth  : body depth behind output face, mm (envelope);  r_env: max envelope radius (incl. lugs)
Angles are measured in the RS model XY plane (atan2(y, x)).
"""
BASE = r"d:/Work/eve.bot/RobStride/Product_Information/Product Literature/CAN2.0"

RS = {
    'RS05': dict(step=BASE + "/RS05/RS05-20261109.stp", b=-1, z_out=30.5, df=0.0, r_disc=15.0, spigot=None,
                 center_r=4.75, out=('M4', 24.0, 6, 0.0), pins=(4.0, 19.0, 3, 30.0, 'pin', 3.0),
                 flange=('M3', 41.5, 8, 22.5), rear=('M3', 38.5, 4, 37.0), depth=44.0, r_env=24.9,
                 peak=5.5, rated=1.8, speed=480, mass=0.243, ratio=7.75, price=499),
    'RS00': dict(step=BASE + "/RS00/RS00-20261117.stp", b=+1, z_out=-6.0, df=1.0, r_disc=17.3, spigot=None,
                 center_r=4.8, out=('M3', 27.0, 6, 30.0), pins=(3.0, 24.5, 3, 0.0, 'hole', 0.0),
                 flange=('M3', 50.0, 6, 0.0), rear=('M3', 38.0, 4, 45.0), depth=52.1, r_env=28.6,
                 peak=14.0, rated=5.0, speed=315, mass=0.310, ratio=10.0, price=598),
    'RS06': dict(step=BASE + "/RS06/RS06-20261030.stp", b=+1, z_out=-1.5, df=1.5, r_disc=18.5, spigot=(24.0, 26.0),
                 center_r=7.5, out=('M4', 24.0, 6, 30.0), pins=(4.0, 24.0, 3, 0.0, 'hole', 0.0),
                 flange=('M3', 82.0, 8, 22.5), rear=('M4', 62.0, 4, 27.0), depth=50.5, r_env=43.6,
                 peak=36.0, rated=11.0, speed=480, mass=0.615, ratio=9.0, price=849),
    'RS03': dict(step=BASE + "/RS03/RS03-20261030.stp", b=+1, z_out=0.0, df=2.5, r_disc=23.0, spigot=(29.5, 35.0),
                 center_r=10.6, out=('M4', 30.4, 6, 0.0), pins=(4.0, 30.4, 3, 30.0, 'hole', 0.0),
                 flange=('M4', 98.0, 8, 22.5), rear=('M4', 72.0, 4, 64.0), depth=56.6, r_env=51.0,
                 peak=60.0, rated=21.0, speed=195, mass=0.928, ratio=9.0, price=999),
}

# JoyIn originals (measured from the assembly)
JOYIN = {
    '10NM': dict(peak=10, speed=235, depth=43.4, r_env=23.5),
    '25NM': dict(peak=25, speed=170, depth=50.8, r_env=28.5),
    '55NM': dict(peak=55, speed=180, depth=58.0, r_env=28.5),
}

# Fastener data: tap drill, clearance, low-head (DIN 7984) counterbore dia / depth, major radius
THREAD = {
    'M2.5': dict(tap=2.05, clr=2.9, cb=5.0, cbd=2.0, maj=1.25),
    'M3': dict(tap=2.5, clr=3.4, cb=5.8, cbd=2.3, maj=1.5),
    'M4': dict(tap=3.3, clr=4.5, cb=7.5, cbd=3.1, maj=2.0),
}

VARIANTS = {
    'rs06': {'10NM': 'RS05', '25NM': 'RS00', '55NM': 'RS06'},
    'rs03': {'10NM': 'RS05', '25NM': 'RS00', '55NM': 'RS03'},
}
S_ADAPTER = 6.0      # adapter thickness at the original mating face, mm
WEB = 0.8            # minimum material web between hole features, mm
EDGE = 0.8           # minimum edge distance, mm
