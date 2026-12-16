// Fictional smart-home dataset. Load into an empty demonstration database.

// Classes
MERGE (Room:CLASS {name: "Room"})
MERGE (Device:CLASS {name: "Device"})
MERGE (Toggleable_device:CLASS {name: "Toggleable_device"})
MERGE (Settable_device:CLASS {name: "Settable_device"})
MERGE (Light:CLASS {name: "Light"})
MERGE (Dimmable_light:CLASS {name: "Dimmable_light"})
MERGE (Appliance:CLASS {name: "Appliance"})
MERGE (Air_conditioner:CLASS {name: "Air_conditioner"})
MERGE (Robot_vacuum:CLASS {name: "Robot_vacuum"})
MERGE (Oven:CLASS {name: "Oven"})
MERGE (Coffee_machine:CLASS {name: "Coffee_machine"})
MERGE (Television:CLASS {name: "Television"})
MERGE (Washing_machine:CLASS {name: "Washing_machine"})
MERGE (Sensor:CLASS {name: "Sensor"})
MERGE (Boolean_sensor:CLASS {name: "Boolean_sensor"})
MERGE (Categorical_sensor:CLASS {name: "Categorical_sensor"})
MERGE (Numeric_sensor:CLASS {name: "Numeric_sensor"})
MERGE (Occupancy_sensor:CLASS {name: "Occupancy_sensor"})
MERGE (Smoke_sensor:CLASS {name: "Smoke_sensor"})
MERGE (Temperature_sensor:CLASS {name: "Temperature_sensor"})
MERGE (Humidity_sensor:CLASS {name: "Humidity_sensor"})
MERGE (Brightness_sensor:CLASS {name: "Brightness_sensor"})

// Class hierarchy
MERGE (Toggleable_device)-[:SUBCLASS_OF]->(Device)
MERGE (Settable_device)-[:SUBCLASS_OF]->(Device)
MERGE (Light)-[:SUBCLASS_OF]->(Toggleable_device)
MERGE (Dimmable_light)-[:SUBCLASS_OF]->(Light)
MERGE (Dimmable_light)-[:SUBCLASS_OF]->(Settable_device)
MERGE (Appliance)-[:SUBCLASS_OF]->(Toggleable_device)
MERGE (Air_conditioner)-[:SUBCLASS_OF]->(Appliance)
MERGE (Air_conditioner)-[:SUBCLASS_OF]->(Settable_device)
MERGE (Robot_vacuum)-[:SUBCLASS_OF]->(Appliance)
MERGE (Oven)-[:SUBCLASS_OF]->(Appliance)
MERGE (Oven)-[:SUBCLASS_OF]->(Settable_device)
MERGE (Coffee_machine)-[:SUBCLASS_OF]->(Appliance)
MERGE (Television)-[:SUBCLASS_OF]->(Appliance)
MERGE (Washing_machine)-[:SUBCLASS_OF]->(Appliance)
MERGE (Sensor)-[:SUBCLASS_OF]->(Device)
MERGE (Boolean_sensor)-[:SUBCLASS_OF]->(Sensor)
MERGE (Categorical_sensor)-[:SUBCLASS_OF]->(Sensor)
MERGE (Numeric_sensor)-[:SUBCLASS_OF]->(Sensor)
MERGE (Occupancy_sensor)-[:SUBCLASS_OF]->(Boolean_sensor)
MERGE (Smoke_sensor)-[:SUBCLASS_OF]->(Boolean_sensor)
MERGE (Temperature_sensor)-[:SUBCLASS_OF]->(Numeric_sensor)
MERGE (Humidity_sensor)-[:SUBCLASS_OF]->(Numeric_sensor)
MERGE (Brightness_sensor)-[:SUBCLASS_OF]->(Categorical_sensor)


// Ceiling_light_1
MERGE (Ceiling_light_1:INSTANCE {name: "Ceiling_light_1", setting: 20, unit: "percent", state: "off"})
MERGE (Ceiling_light_1)-[:INSTANCE_OF]->(Dimmable_light)

// Ceiling_light_2
MERGE (Ceiling_light_2:INSTANCE {name: "Ceiling_light_2", state: "off"})
MERGE (Ceiling_light_2)-[:INSTANCE_OF]->(Light)

// Ceiling_light_3
MERGE (Ceiling_light_3:INSTANCE {name: "Ceiling_light_3", state: "on"})
MERGE (Ceiling_light_3)-[:INSTANCE_OF]->(Light)

// Ceiling_light_4
MERGE (Ceiling_light_4:INSTANCE {name: "Ceiling_light_4", state: "off"})
MERGE (Ceiling_light_4)-[:INSTANCE_OF]->(Light)

// Ceiling_light_5
MERGE (Ceiling_light_5:INSTANCE {name: "Ceiling_light_5", state: "off"})
MERGE (Ceiling_light_5)-[:INSTANCE_OF]->(Light)

// Lamp_1
MERGE (Lamp_1:INSTANCE {name: "Lamp_1", setting: 20, unit: "percent", state: "off"})
MERGE (Lamp_1)-[:INSTANCE_OF]->(Dimmable_light)

// Lamp_2
MERGE (Lamp_2:INSTANCE {name: "Lamp_2", setting: 50, unit: "percent", state: "on"})
MERGE (Lamp_2)-[:INSTANCE_OF]->(Dimmable_light)

// Lamp_3
MERGE (Lamp_3:INSTANCE {name: "Lamp_3", state: "off"})
MERGE (Lamp_3)-[:INSTANCE_OF]->(Light)

// Air_conditioner_1
MERGE (Air_conditioner_1:INSTANCE {name: "Air_conditioner_1", setting: 20, unit: "C", state: "on"})
MERGE (Air_conditioner_1)-[:INSTANCE_OF]->(Air_conditioner)

// Air_conditioner_2
MERGE (Air_conditioner_2:INSTANCE {name: "Air_conditioner_2", setting: 16, unit: "C", state: "off"})
MERGE (Air_conditioner_2)-[:INSTANCE_OF]->(Air_conditioner)

// Robot_vacuum_1
MERGE (Robot_vacuum_1:INSTANCE {name: "Robot_vacuum_1", state: "off"})
MERGE (Robot_vacuum_1)-[:INSTANCE_OF]->(Robot_vacuum)

// Oven_1
MERGE (Oven_1:INSTANCE {name: "Oven_1", setting: 180, unit: "C", state: "on"})
MERGE (Oven_1)-[:INSTANCE_OF]->(Oven)

// Coffee_machine_1
MERGE (Coffee_machine_1:INSTANCE {name: "Coffee_machine_1", state: "off"})
MERGE (Coffee_machine_1)-[:INSTANCE_OF]->(Coffee_machine)

// Television_1
MERGE (Television_1:INSTANCE {name: "Television_1", state: "on"})
MERGE (Television_1)-[:INSTANCE_OF]->(Television)

// Washing_machine_1
MERGE (Washing_machine_1:INSTANCE {name: "Washing_machine_1", state: "on"})
MERGE (Washing_machine_1)-[:INSTANCE_OF]->(Washing_machine)

// Temperature_sensor_1
MERGE (Temperature_sensor_1:INSTANCE {name: "Temperature_sensor_1", value: 20, unit: "C"})
MERGE (Temperature_sensor_1)-[:INSTANCE_OF]->(Temperature_sensor)

// Occupancy_sensor_1
MERGE (Occupancy_sensor_1:INSTANCE {name: "Occupancy_sensor_1", value: false})
MERGE (Occupancy_sensor_1)-[:INSTANCE_OF]->(Occupancy_sensor)

// Occupancy_sensor_2
MERGE (Occupancy_sensor_2:INSTANCE {name: "Occupancy_sensor_2", value: false})
MERGE (Occupancy_sensor_2)-[:INSTANCE_OF]->(Occupancy_sensor)

// Occupancy_sensor_3
MERGE (Occupancy_sensor_3:INSTANCE {name: "Occupancy_sensor_3", value: true})
MERGE (Occupancy_sensor_3)-[:INSTANCE_OF]->(Occupancy_sensor)

// Occupancy_sensor_4
MERGE (Occupancy_sensor_4:INSTANCE {name: "Occupancy_sensor_4", value: true})
MERGE (Occupancy_sensor_4)-[:INSTANCE_OF]->(Occupancy_sensor)

// Occupancy_sensor_5
MERGE (Occupancy_sensor_5:INSTANCE {name: "Occupancy_sensor_5", value: false})
MERGE (Occupancy_sensor_5)-[:INSTANCE_OF]->(Occupancy_sensor)

// Smoke_sensor_1
MERGE (Smoke_sensor_1:INSTANCE {name: "Smoke_sensor_1", value: true})
MERGE (Smoke_sensor_1)-[:INSTANCE_OF]->(Smoke_sensor)

// Humidity_sensor_1
MERGE (Humidity_sensor_1:INSTANCE {name: "Humidity_sensor_1", value: 40, unit: "percent"})
MERGE (Humidity_sensor_1)-[:INSTANCE_OF]->(Humidity_sensor)

// Brightness_sensor_1
MERGE (Brightness_sensor_1:INSTANCE {name: "Brightness_sensor_1", value: "low"})
MERGE (Brightness_sensor_1)-[:INSTANCE_OF]->(Brightness_sensor)

// Rooms
// Bedroom
MERGE (Bedroom:INSTANCE {name: "Bedroom"})
MERGE (Bedroom)-[:INSTANCE_OF]->(Room)
MERGE (Bedroom)-[:CONTAINS]->(Ceiling_light_1)
MERGE (Bedroom)-[:CONTAINS]->(Lamp_1)
MERGE (Bedroom)-[:CONTAINS]->(Air_conditioner_2)
MERGE (Bedroom)-[:CONTAINS]->(Occupancy_sensor_3)
MERGE (Bedroom)-[:CONTAINS]->(Humidity_sensor_1)

// Kitchen
MERGE (Kitchen:INSTANCE {name: "Kitchen"})
MERGE (Kitchen)-[:INSTANCE_OF]->(Room)
MERGE (Kitchen)-[:CONTAINS]->(Ceiling_light_3)
MERGE (Kitchen)-[:CONTAINS]->(Oven_1)
MERGE (Kitchen)-[:CONTAINS]->(Coffee_machine_1)
MERGE (Kitchen)-[:CONTAINS]->(Temperature_sensor_1)
MERGE (Kitchen)-[:CONTAINS]->(Occupancy_sensor_2)
MERGE (Kitchen)-[:CONTAINS]->(Smoke_sensor_1)

// Living Room
MERGE (Living_room:INSTANCE {name: "Living_room"})
MERGE (Living_room)-[:INSTANCE_OF]->(Room)
MERGE (Living_room)-[:CONTAINS]->(Ceiling_light_5)
MERGE (Living_room)-[:CONTAINS]->(Lamp_3)
MERGE (Living_room)-[:CONTAINS]->(Air_conditioner_1)
MERGE (Living_room)-[:CONTAINS]->(Television_1)
MERGE (Living_room)-[:CONTAINS]->(Occupancy_sensor_1)
MERGE (Living_room)-[:CONTAINS]->(Brightness_sensor_1)

// Bathroom
MERGE (Bathroom:INSTANCE {name: "Bathroom"})
MERGE (Bathroom)-[:INSTANCE_OF]->(Room)
MERGE (Bathroom)-[:CONTAINS]->(Ceiling_light_4)
MERGE (Bathroom)-[:CONTAINS]->(Robot_vacuum_1)
MERGE (Bathroom)-[:CONTAINS]->(Washing_machine_1)
MERGE (Bathroom)-[:CONTAINS]->(Occupancy_sensor_5)

// Study
MERGE (Study:INSTANCE {name: "Study"})
MERGE (Study)-[:INSTANCE_OF]->(Room)
MERGE (Study)-[:CONTAINS]->(Ceiling_light_2)
MERGE (Study)-[:CONTAINS]->(Lamp_2)
MERGE (Study)-[:CONTAINS]->(Occupancy_sensor_4)

// Device locations
MERGE (Ceiling_light_1)-[:LOCATED_IN]->(Bedroom)
MERGE (Ceiling_light_2)-[:LOCATED_IN]->(Study)
MERGE (Ceiling_light_3)-[:LOCATED_IN]->(Kitchen)
MERGE (Ceiling_light_4)-[:LOCATED_IN]->(Bathroom)
MERGE (Ceiling_light_5)-[:LOCATED_IN]->(Living_room)
MERGE (Lamp_1)-[:LOCATED_IN]->(Bedroom)
MERGE (Lamp_2)-[:LOCATED_IN]->(Study)
MERGE (Lamp_3)-[:LOCATED_IN]->(Living_room)
MERGE (Air_conditioner_1)-[:LOCATED_IN]->(Living_room)
MERGE (Air_conditioner_2)-[:LOCATED_IN]->(Bedroom)
MERGE (Robot_vacuum_1)-[:LOCATED_IN]->(Bathroom)
MERGE (Oven_1)-[:LOCATED_IN]->(Kitchen)
MERGE (Coffee_machine_1)-[:LOCATED_IN]->(Kitchen)
MERGE (Television_1)-[:LOCATED_IN]->(Living_room)
MERGE (Washing_machine_1)-[:LOCATED_IN]->(Bathroom)
MERGE (Temperature_sensor_1)-[:LOCATED_IN]->(Kitchen)
MERGE (Occupancy_sensor_1)-[:LOCATED_IN]->(Living_room)
MERGE (Occupancy_sensor_2)-[:LOCATED_IN]->(Kitchen)
MERGE (Occupancy_sensor_3)-[:LOCATED_IN]->(Bedroom)
MERGE (Occupancy_sensor_4)-[:LOCATED_IN]->(Study)
MERGE (Occupancy_sensor_5)-[:LOCATED_IN]->(Bathroom)
MERGE (Smoke_sensor_1)-[:LOCATED_IN]->(Kitchen)
MERGE (Humidity_sensor_1)-[:LOCATED_IN]->(Bedroom)
MERGE (Brightness_sensor_1)-[:LOCATED_IN]->(Living_room);

// Materialize inherited class memberships
MATCH (i:INSTANCE)-[:INSTANCE_OF]->(c:CLASS)
MATCH (c)-[:SUBCLASS_OF*]->(superclass:CLASS)  // Traverse the class hierarchy
MERGE (i)-[:INSTANCE_OF]->(superclass);
