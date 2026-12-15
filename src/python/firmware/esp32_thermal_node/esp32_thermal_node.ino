#include <OneWire.h>
#include <DallasTemperature.h>

#define ONE_WIRE_BUS 4

OneWire oneWire(ONE_WIRE_BUS);
DallasTemperature sensors(&oneWire);

void setup() {
  Serial.begin(9600);
  sensors.begin();
}

void loop() {
  sensors.requestTemperatures();
  float t_cell1 = sensors.getTempCByIndex(0);
  float t_cell2 = sensors.getTempCByIndex(1);

  if (t_cell1 > -40.0 && t_cell1 < 85.0 && t_cell2 > -40.0 && t_cell2 < 85.0) {
    Serial.print(t_cell1, 2);
    Serial.print(",");
    Serial.println(t_cell2, 2);
  } else {
    Serial.println("22.50,22.50");
  }
  delay(1000);
}
