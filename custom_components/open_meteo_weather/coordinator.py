import asyncio,logging
from datetime import datetime, timedelta
from time import monotonic
import async_timeout
from aiohttp import ClientError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator,UpdateFailed
from homeassistant.util import dt as dt_util
from .const import *
_LOGGER=logging.getLogger(__name__)
class Coordinator(DataUpdateCoordinator):
 def __init__(self,hass,entry):
  self.entry=entry;self.store=Store(hass,1,f"{DOMAIN}.cache.{entry.entry_id}");self.last_success=None;self.last_error=None;self.response_time_ms=None;self.using_stale_data=False;self.cache_saved_at=None
  super().__init__(hass,_LOGGER,name=DOMAIN,update_interval=timedelta(minutes=entry.options.get(CONF_SCAN_INTERVAL,entry.data.get(CONF_SCAN_INTERVAL,DEFAULT_SCAN_INTERVAL))),always_update=False)
 def index(self):
  # Current and hourly timestamps use the same local API timezone.
  data=self.data or {}
  times=data.get("hourly",{}).get("time",[])
  now=data.get("current",{}).get("time")
  if not isinstance(now,str):return None
  try:
   hour=datetime.fromisoformat(now).replace(minute=0,second=0,microsecond=0)
  except ValueError:
   return None
  for i,t in enumerate(times):
   if not isinstance(t,str):continue
   try:
    if datetime.fromisoformat(t)==hour:return i
   except ValueError:
    continue
  return None
 def value(self,key):
  data=self.data or {}
  cur=data.get("current",{})
  if key in cur:return cur[key]
  vals=data.get("hourly",{}).get(key,[]);i=self.index()
  return vals[i] if i is not None and i<len(vals) else None
 async def _async_update_data(self):
  groups=self.entry.options.get(CONF_ADVANCED_GROUPS,self.entry.data.get(CONF_ADVANCED_GROUPS,[]));extra=[v for g in groups for v in GROUPS.get(g,())];get=lambda k,d:self.entry.options.get(k,self.entry.data.get(k,d))
  params={"latitude":get("latitude",None),"longitude":get("longitude",None),"current":",".join(CURRENT),"hourly":",".join((*HOURLY,*extra)),"daily":",".join(DAILY),"timezone":"auto","forecast_days":get(CONF_FORECAST_DAYS,DEFAULT_FORECAST_DAYS),"forecast_hours":get(CONF_HOURLY_HOURS,DEFAULT_HOURLY_HOURS)};model=get(CONF_MODEL,"auto")
  if model!="auto":params["models"]=model
  err=None
  for attempt in range(3):
   try:
    start=monotonic()
    async with async_timeout.timeout(20):r=await async_get_clientsession(self.hass).get(API_URL,params=params);payload=await r.json(content_type=None)
    self.response_time_ms=round((monotonic()-start)*1000)
    if r.status!=200 or payload.get("error"):raise UpdateFailed(f"Open-Meteo HTTP {r.status}: {payload.get('reason','unknown API error')}")
    self.last_success=dt_util.utcnow().isoformat();self.cache_saved_at=self.last_success;self.last_error=None;self.using_stale_data=False;await self.store.async_save({"saved_at":self.cache_saved_at,"payload":payload});return payload
   except (ClientError,TimeoutError,ValueError,UpdateFailed) as ex:
    err=ex
    if attempt<2:await asyncio.sleep(2**attempt)
  self.last_error=str(err);cached=await self.store.async_load()
  if cached and cached.get("payload"):self.using_stale_data=True;self.cache_saved_at=cached.get("saved_at");return cached["payload"]
  raise UpdateFailed(f"Open-Meteo request failed after 3 attempts: {err}") from err
