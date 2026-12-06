from homeassistant.components.sensor import SensorEntity,SensorDeviceClass,SensorStateClass
from .const import DOMAIN,CONF_ADVANCED_GROUPS
from .entity import Entity
CODES={0:("Clear sky","sunny"),1:("Mainly clear","sunny"),2:("Partly cloudy","partlycloudy"),3:("Overcast","cloudy"),45:("Fog","fog"),48:("Depositing rime fog","fog"),51:("Light drizzle","rainy"),53:("Moderate drizzle","rainy"),55:("Dense drizzle","pouring"),56:("Light freezing drizzle","rainy"),57:("Dense freezing drizzle","pouring"),61:("Slight rain","rainy"),63:("Moderate rain","rainy"),65:("Heavy rain","pouring"),66:("Light freezing rain","rainy"),67:("Heavy freezing rain","pouring"),71:("Slight snowfall","snowy"),73:("Moderate snowfall","snowy"),75:("Heavy snowfall","snowy-heavy"),77:("Snow grains","snowy"),80:("Slight rain showers","rainy"),81:("Moderate rain showers","rainy"),82:("Violent rain showers","pouring"),85:("Slight snow showers","snowy"),86:("Heavy snow showers","snowy-heavy"),95:("Thunderstorm","lightning-rainy"),96:("Thunderstorm with slight hail","lightning-rainy"),99:("Thunderstorm with heavy hail","lightning-rainy")}
DESCRIPTIONS_PL = {
 0: 'Bezchmurnie',
 1: 'Przeważnie bezchmurnie',
 2: 'Częściowe zachmurzenie',
 3: 'Całkowite zachmurzenie',
 45: 'Mgła',
 48: 'Mgła osadzająca szadź',
 51: 'Słaba mżawka',
 53: 'Umiarkowana mżawka',
 55: 'Silna mżawka',
 56: 'Słaba marznąca mżawka',
 57: 'Silna marznąca mżawka',
 61: 'Słabe opady deszczu',
 63: 'Umiarkowane opady deszczu',
 65: 'Silne opady deszczu',
 66: 'Słabe opady marznącego deszczu',
 67: 'Silne opady marznącego deszczu',
 71: 'Słabe opady śniegu',
 73: 'Umiarkowane opady śniegu',
 75: 'Silne opady śniegu',
 77: 'Śnieg ziarnisty',
 80: 'Słabe przelotne opady deszczu',
 81: 'Umiarkowane przelotne opady deszczu',
 82: 'Bardzo silne przelotne opady deszczu',
 85: 'Słabe przelotne opady śniegu',
 86: 'Silne przelotne opady śniegu',
 95: 'Burza',
 96: 'Burza z niewielkim gradem',
 99: 'Burza z silnym gradem',
}

def weather_description(coordinator, code):
 language = getattr(coordinator.hass.config, "language", "en") or "en"
 if language.lower().split("-")[0] == "pl":
  return DESCRIPTIONS_PL.get(code, "Nieznany kod pogody")
 return CODES.get(code, ("Unknown weather code", "exceptional"))[0]

CORE=[("temperature_2m","Temperature","°C","mdi:thermometer",SensorDeviceClass.TEMPERATURE,()),("apparent_temperature","Apparent Temperature","°C","mdi:thermometer-lines",SensorDeviceClass.TEMPERATURE,()),("dew_point_2m","Dew Point","°C","mdi:thermometer-water",SensorDeviceClass.TEMPERATURE,()),("relative_humidity_2m","Relative Humidity","%","mdi:water-percent",SensorDeviceClass.HUMIDITY,()),("precipitation","Precipitation","mm","mdi:weather-pouring",SensorDeviceClass.PRECIPITATION,("rain","showers","snowfall")),("precipitation_probability","Precipitation Probability","%","mdi:weather-rainy",None,()),("pressure_msl","Sea Level Pressure","hPa","mdi:gauge",SensorDeviceClass.ATMOSPHERIC_PRESSURE,("surface_pressure",)),("cloud_cover","Cloud Cover","%","mdi:weather-cloudy",None,("cloud_cover_low","cloud_cover_mid","cloud_cover_high")),("visibility","Visibility","km","mdi:eye-outline",None,()),("wind_speed_10m","Wind","km/h","mdi:weather-windy",SensorDeviceClass.WIND_SPEED,("wind_direction_10m","wind_gusts_10m","wind_speed_80m","wind_direction_80m","wind_speed_120m","wind_direction_120m","wind_speed_180m","wind_direction_180m")),("uv_index","UV Index",None,"mdi:weather-sunny-alert",None,("uv_index_clear_sky",)),("sunshine_duration","Sunshine Duration","s","mdi:white-balance-sunny",SensorDeviceClass.DURATION,()),("shortwave_radiation","Solar Radiation","W/m²","mdi:solar-power",SensorDeviceClass.IRRADIANCE,("direct_radiation","diffuse_radiation","direct_normal_irradiance","global_tilted_irradiance","terrestrial_radiation"))]
async def async_setup_entry(hass,entry,add):
 c=hass.data[DOMAIN][entry.entry_id];groups=entry.options.get(CONF_ADVANCED_GROUPS,entry.data.get(CONF_ADVANCED_GROUPS,[]));entities=[Grouped(c,entry,*d) for d in CORE]+[WeatherCode(c,entry)]
 if "comfort" in groups:entities.append(Simple(c,entry,"wet_bulb_temperature_2m","Wet Bulb Temperature","°C","mdi:thermometer-water",SensorDeviceClass.TEMPERATURE))
 if "severe" in groups:entities.append(Instability(c,entry))
 if "atmospheric" in groups:entities.append(Atmospheric(c,entry))
 if "aviation" in groups:entities.append(Simple(c,entry,"freezing_level_height","Freezing Level Height","m","mdi:snowflake-thermometer",SensorDeviceClass.DISTANCE))
 if "snow" in groups:entities.append(Simple(c,entry,"snow_depth","Snow Depth","m","mdi:snowflake-alert",SensorDeviceClass.DISTANCE))
 if "daily_summary" in groups:entities += [Daily(c,entry,0,"today","Today"),Daily(c,entry,1,"tomorrow","Tomorrow")]
 add(entities)
class Grouped(Entity,SensorEntity):
 def __init__(self,c,e,key,name,unit,icon,dc,attrs):super().__init__(c,e);self.key=key;self.attrs=attrs;self._attr_name=name;self._attr_unique_id=f"{e.entry_id}_{key}";self._attr_native_unit_of_measurement=unit;self._attr_icon=icon;self._attr_device_class=dc;self._attr_state_class=SensorStateClass.MEASUREMENT
 @property
 def native_value(self):
  v=self.coordinator.value(self.key);return round(v/1000,1) if self.key=="visibility" and v is not None else v
 @property
 def available(self):return super().available and self.native_value is not None
 @property
 def extra_state_attributes(self):
  attrs={k:self.coordinator.value(k) for k in self.attrs if self.coordinator.value(k) is not None}
  if self.key=="precipitation":
   current=self.coordinator.data.get("current",{})
   attrs["snowfall_cm"]=current.get("snowfall")
   attrs["snowfall_interval_seconds"]=current.get("interval")
  return attrs
class WeatherCode(Entity,SensorEntity):
 _attr_name="Weather Code";_attr_icon="mdi:weather-partly-cloudy"
 def __init__(self,c,e):super().__init__(c,e);self._attr_unique_id=f"{e.entry_id}_weather_code"
 @property
 def native_value(self):return self.coordinator.value("weather_code")
 @property
 def available(self):return super().available and self.native_value is not None
 @property
 def extra_state_attributes(self):
  description,condition=CODES.get(self.native_value,("Unknown weather code","exceptional"));day=self.coordinator.value("is_day")==1
  if self.native_value in (0,1) and not day:condition="clear-night"
  return {"description":weather_description(self.coordinator, self.native_value),"description_pl":DESCRIPTIONS_PL.get(self.native_value,"Nieznany kod pogody"),"is_day":day}
class Simple(Entity,SensorEntity):
 def __init__(self,c,e,key,name,unit,icon,dc=None):super().__init__(c,e);self.key=key;self._attr_name=name;self._attr_unique_id=f"{e.entry_id}_{key}";self._attr_native_unit_of_measurement=unit;self._attr_icon=icon;self._attr_device_class=dc;self._attr_state_class=SensorStateClass.MEASUREMENT
 @property
 def native_value(self):return self.coordinator.value(self.key)
 @property
 def available(self):return super().available and self.native_value is not None
class Instability(Simple):
 def __init__(self,c,e):super().__init__(c,e,"cape","Atmospheric Instability","J/kg","mdi:weather-lightning") ;self._attr_unique_id=f"{e.entry_id}_atmospheric_instability"
 @property
 def extra_state_attributes(self):return {"cape_jkg":self.coordinator.value("cape"),"lifted_index":self.coordinator.value("lifted_index"),"convective_inhibition_jkg":self.coordinator.value("convective_inhibition")}
class Atmospheric(Simple):
 def __init__(self,c,e):super().__init__(c,e,"boundary_layer_height","Boundary Layer Height","m","mdi:image-filter-hdr",SensorDeviceClass.DISTANCE)
 @property
 def extra_state_attributes(self):return {"total_column_water_vapour_kgm2":self.coordinator.value("total_column_integrated_water_vapour")}
class Daily(Entity,SensorEntity):
 _attr_icon="mdi:calendar-today"
 def __init__(self,c,e,i,key,name):super().__init__(c,e);self.i=i;self._attr_name=name;self._attr_unique_id=f"{e.entry_id}_{key}"
 def item(self,key):
  v=self.coordinator.data.get("daily",{}).get(key,[]);return v[self.i] if self.i<len(v) else None
 @property
 def native_value(self):return CODES.get(self.item("weather_code"),("Unknown","exceptional"))[1] if self.item("weather_code") is not None else None
 @property
 def extra_state_attributes(self):
  code=self.item("weather_code");return {"weather_code":code,"description":weather_description(self.coordinator, code),"description_pl":DESCRIPTIONS_PL.get(code,"Nieznany kod pogody"),"high_temperature_c":self.item("temperature_2m_max"),"low_temperature_c":self.item("temperature_2m_min"),"precipitation_probability_percent":self.item("precipitation_probability_max"),"snowfall_sum_cm":self.item("snowfall_sum"),"forecast_date":self.item("time")}
