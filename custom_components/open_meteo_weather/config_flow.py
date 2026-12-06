import voluptuous as vol
from homeassistant import config_entries
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig
from .const import *
def schema(v,hass,name):
 d={vol.Required("latitude",default=v.get("latitude",hass.config.latitude)):vol.All(vol.Coerce(float),vol.Range(min=-90,max=90)),vol.Required("longitude",default=v.get("longitude",hass.config.longitude)):vol.All(vol.Coerce(float),vol.Range(min=-180,max=180)),vol.Required(CONF_MODEL,default=v.get(CONF_MODEL,"auto")):SelectSelector(SelectSelectorConfig(options=list(MODELS), translation_key="weather_model")),vol.Required(CONF_ADVANCED_GROUPS,default=v.get(CONF_ADVANCED_GROUPS,[])):SelectSelector(SelectSelectorConfig(options=list(GROUPS), multiple=True, translation_key="advanced_groups")),vol.Required(CONF_FORECAST_DAYS,default=v.get(CONF_FORECAST_DAYS,7)):vol.All(vol.Coerce(int),vol.Range(min=1,max=16)),vol.Required(CONF_HOURLY_HOURS,default=v.get(CONF_HOURLY_HOURS,168)):vol.All(vol.Coerce(int),vol.Range(min=12,max=384)),vol.Required(CONF_SCAN_INTERVAL,default=v.get(CONF_SCAN_INTERVAL,15)):vol.All(vol.Coerce(int),vol.Range(min=5,max=120))}
 return vol.Schema({vol.Required(CONF_NAME,default="Open-Meteo Weather"):str,**d} if name else d)
class Flow(config_entries.ConfigFlow,domain=DOMAIN):
 VERSION=2
 async def async_step_user(self,user_input=None):
  if user_input:
   title=user_input.pop(CONF_NAME);await self.async_set_unique_id(f"{user_input['latitude']:.4f},{user_input['longitude']:.4f}");self._abort_if_unique_id_configured();return self.async_create_entry(title=title,data=user_input)
  return self.async_show_form(step_id="user",data_schema=schema({},self.hass,True))
 @staticmethod
 @callback
 def async_get_options_flow(entry):return Options()
class Options(config_entries.OptionsFlow):
 async def async_step_init(self,user_input=None):
  if user_input:return self.async_create_entry(title="",data=user_input)
  return self.async_show_form(step_id="init",data_schema=schema({**self.config_entry.data,**self.config_entry.options},self.hass,False))
