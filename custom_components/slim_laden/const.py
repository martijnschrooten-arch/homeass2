"""Constanten voor Slim Laden."""

DOMAIN = "slim_laden"

# --- Algemene (hub) instellingen ---
CONF_GRID_POWER = "grid_power_sensor"          # P1 netvermogen, W (+ = afname, - = teruglevering)
CONF_GRID_INVERTED = "grid_inverted"           # True als jouw meter + = teruglevering
CONF_PRICE_SENSOR = "price_sensor"             # sensor met prijs-attribuut (lijst)
CONF_PRICE_ATTRIBUTE = "price_attribute"       # naam van het attribuut met de prijzenlijst
CONF_MAX_GRID_POWER = "max_grid_power"         # aansluitgrens in W
CONF_UPDATE_INTERVAL = "update_interval"       # herberekening in seconden
CONF_PV_POWER_SENSOR = "pv_power_sensor"       # actuele PV-productie in W (optioneel, i.p.v. P1-teruglevering)
CONF_PV_POWER_THRESHOLD = "pv_power_threshold" # drempel in W waarboven "genoeg zon"

DEFAULT_UPDATE_INTERVAL = 30
DEFAULT_MAX_GRID_POWER = 13800
DEFAULT_PRICE_ATTRIBUTE = "prices"

# --- Vooraf ingevulde waarden uit dit specifieke huishouden ---
# Pas deze aan als je installatie wijzigt.
DEFAULT_GRID_POWER = "sensor.p1_meter_power"
DEFAULT_PRICE_SENSOR = "sensor.entso_average_electricity_price"
DEFAULT_PV_POWER_SENSOR = "sensor.power_production_now_2"
DEFAULT_PV_POWER_THRESHOLD = 750

# --- Per-apparaat instellingen ---
CONF_DEVICES = "devices"
CONF_DEV_NAME = "name"
CONF_DEV_SWITCH = "switch_entity"              # de te schakelen switch (start-methode 'switch')
CONF_DEV_START_METHOD = "start_method"         # 'switch' of 'select'
CONF_DEV_SELECT_ENTITY = "select_entity"       # select-entiteit (start-methode 'select')
CONF_DEV_SELECT_OPTION = "select_option"       # optie om te kiezen bij start, bijv. 'run'
CONF_DEV_RUN_SENSOR = "run_sensor"             # sensor die de machinestatus toont
CONF_DEV_RUN_SENSOR_STATES = "run_sensor_states"  # statussen die 'draait nu' betekenen
CONF_DEV_POWER = "power"                       # verbruik in W wanneer aan
CONF_DEV_PRIORITY = "priority"                 # lager getal = hogere prioriteit
CONF_DEV_DEADLINE = "deadline"                 # "07:00" — klaar voor dit tijdstip (vast, terugval)
CONF_DEV_DEADLINE_ENTITY = "deadline_entity"   # optioneel: input_datetime/time helper die de vaste tijd overrulet
CONF_DEV_START_AFTER = "start_after"           # "niet eerder dan" tijd (uu:mm), optioneel
CONF_DEV_RUN_HOURS = "run_hours"               # benodigde draaiuren (vast blok)
CONF_DEV_SOC_SENSOR = "soc_sensor"             # optioneel: accu% (voor de auto)
CONF_DEV_CAPACITY = "capacity_kwh"             # optioneel: accucapaciteit kWh
CONF_DEV_TARGET_SOC = "target_soc"             # optioneel: doel-accu% (default 100)
CONF_DEV_INTERRUPTIBLE = "interruptible"       # mag de stroom eraf en weer aan?
CONF_DEV_AUTO_RESET = "auto_reset"             # 'mag zoeken'-knop springt uit als het apparaat klaar is
CONF_DEV_READY_STATES = "ready_states"         # statussen die "wil stroom" betekenen
CONF_DEV_READY_SENSOR = "ready_sensor"         # optioneel: sensor die aangeeft of apparaat klaarstaat
CONF_DEV_REQUIRE_ON = "require_on"              # optioneel: binary_sensor die 'on' MOET zijn (bijv. afstandsbediening)

# --- Regelbaar vermogen (voor de laadpaal) ---
CONF_DEV_CURRENT_ENTITY = "current_entity"     # number-entiteit voor laadstroom in A
CONF_DEV_MIN_CURRENT = "min_current"           # minimale laadstroom (A), meestal 6
CONF_DEV_MAX_CURRENT = "max_current"           # maximale laadstroom (A)
CONF_DEV_PHASES = "phases"                     # 1 of 3, om A naar W om te rekenen
CONF_DEV_SOLAR_ONLY_FILL = "solar_prefer"      # zon meepakken maar min. bijpassen uit net

VOLTAGE_PER_PHASE = 230                          # NL standaard

# Beslissings-uitkomsten (voor de sensor die de reden toont)
REASON_SOLAR = "zon"
REASON_CHEAP = "goedkoop_net"
REASON_DEADLINE = "deadline_nadert"
REASON_WAIT = "wachten"
REASON_DONE = "klaar"
REASON_IDLE = "geen_vraag"
REASON_BLOCKED_GRID = "aansluiting_vol"

# --- Vooraf ingevulde apparaten uit het gesprek ---
# Deze verschijnen als voorgestelde standaard bij de eerste installatie.
# De auto is compleet; wasmachine en droger hebben nog een echte switch nodig.
PRESET_DEVICES = [
    {
        CONF_DEV_NAME: "Auto",
        CONF_DEV_SWITCH: "switch.gpn040115_opladen",
        CONF_DEV_POWER: 11040,
        CONF_DEV_PRIORITY: 1,
        CONF_DEV_DEADLINE: "07:00",
        CONF_DEV_DEADLINE_ENTITY: None,
        CONF_DEV_START_AFTER: None,
        CONF_DEV_RUN_HOURS: 0,
        CONF_DEV_INTERRUPTIBLE: True,
        CONF_DEV_AUTO_RESET: False,
        CONF_DEV_READY_SENSOR: "sensor.gpn040115_opladermodus",
        CONF_DEV_READY_STATES: ["Wachten", "Opladen"],
        CONF_DEV_SOC_SENSOR: "sensor.volvo_xc40_batterij",
        CONF_DEV_CAPACITY: 78,
        CONF_DEV_TARGET_SOC: 100,
        CONF_DEV_CURRENT_ENTITY: "number.gpn040115_laadstroom",
        CONF_DEV_MIN_CURRENT: 6,
        CONF_DEV_MAX_CURRENT: 16,
        CONF_DEV_PHASES: 3,
        CONF_DEV_SOLAR_ONLY_FILL: True,
    },
    {
        CONF_DEV_NAME: "Wasmachine",
        CONF_DEV_START_METHOD: "select",
        CONF_DEV_SELECT_ENTITY: "select.wasmachine",
        CONF_DEV_SELECT_OPTION: "run",
        CONF_DEV_RUN_SENSOR: "sensor.wasmachine_machinestatus",
        CONF_DEV_RUN_SENSOR_STATES: ["run", "running", "busy", "on", "washing"],
        CONF_DEV_SWITCH: "switch.WIJZIG_MIJ_wasmachine",
        CONF_DEV_POWER: 2000,
        CONF_DEV_PRIORITY: 2,
        CONF_DEV_DEADLINE: "07:00",
        CONF_DEV_DEADLINE_ENTITY: None,
        CONF_DEV_START_AFTER: None,
        CONF_DEV_RUN_HOURS: 2,
        CONF_DEV_INTERRUPTIBLE: False,
        CONF_DEV_AUTO_RESET: True,
        CONF_DEV_READY_SENSOR: None,
        CONF_DEV_REQUIRE_ON: "binary_sensor.wasmachine_afstandsbediening",
        CONF_DEV_READY_STATES: [],
        CONF_DEV_SOC_SENSOR: None,
        CONF_DEV_CAPACITY: None,
        CONF_DEV_TARGET_SOC: 100,
    },
    {
        CONF_DEV_NAME: "Droger",
        CONF_DEV_START_METHOD: "select",
        CONF_DEV_SELECT_ENTITY: "select.droger",
        CONF_DEV_SELECT_OPTION: "run",
        CONF_DEV_RUN_SENSOR: "sensor.droger_machinestatus",
        CONF_DEV_RUN_SENSOR_STATES: ["run", "running", "busy", "on", "washing"],
        CONF_DEV_SWITCH: "switch.WIJZIG_MIJ_droger",
        CONF_DEV_POWER: 2500,
        CONF_DEV_PRIORITY: 3,
        CONF_DEV_DEADLINE: "07:00",
        CONF_DEV_DEADLINE_ENTITY: None,
        CONF_DEV_START_AFTER: None,
        CONF_DEV_RUN_HOURS: 2,
        CONF_DEV_INTERRUPTIBLE: False,
        CONF_DEV_AUTO_RESET: True,
        CONF_DEV_READY_SENSOR: None,
        CONF_DEV_REQUIRE_ON: "binary_sensor.droger_afstandsbediening",
        CONF_DEV_READY_STATES: [],
        CONF_DEV_SOC_SENSOR: None,
        CONF_DEV_CAPACITY: None,
        CONF_DEV_TARGET_SOC: 100,
    },
    {
        CONF_DEV_NAME: "Vaatwasser",
        CONF_DEV_SWITCH: "switch.vaatwasser_inschakelen",
        CONF_DEV_START_METHOD: "switch",
        CONF_DEV_RUN_SENSOR: "sensor.vaatwasser_status",
        CONF_DEV_RUN_SENSOR_STATES: ["actief", "Actief", "running", "Run"],
        CONF_DEV_REQUIRE_ON: "binary_sensor.vaatwasser_start_op_afstand",
        CONF_DEV_POWER: 2000,
        CONF_DEV_PRIORITY: 4,
        CONF_DEV_DEADLINE: "07:00",
        CONF_DEV_DEADLINE_ENTITY: None,
        CONF_DEV_START_AFTER: None,
        CONF_DEV_RUN_HOURS: 2,
        CONF_DEV_INTERRUPTIBLE: False,
        CONF_DEV_AUTO_RESET: True,
        CONF_DEV_READY_SENSOR: None,
        CONF_DEV_READY_STATES: [],
        CONF_DEV_SOC_SENSOR: None,
        CONF_DEV_CAPACITY: None,
        CONF_DEV_TARGET_SOC: 100,
    },
]
