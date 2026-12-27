import asyncio, os, time, uuid, httpx

class TMSClient:
    def __init__(self, base_url=None, api_key=None):
        self.base=(base_url or os.getenv('TMS_BASE_URL','https://d2fx6o52qv8n2b.cloudfront.net')).rstrip('/')
        self.key=api_key or os.getenv('TMS_API_KEY','')
        self._last=0.0
    async def request(self, method, path, *, json=None, params=None, idem=None):
        headers={'Authorization':f'Bearer {self.key}'}
        if idem: headers['Idempotency-Key']=idem
        last=None
        for attempt in range(5):
            # Conservative client-side pacing, below 30 RPM.
            wait=max(0,2.1-(time.monotonic()-self._last))
            if wait: await asyncio.sleep(wait)
            try:
                async with httpx.AsyncClient(timeout=20) as client:
                    r=await client.request(method,self.base+path,headers=headers,json=json,params=params)
                self._last=time.monotonic()
                if r.status_code==429:
                    delay=float(r.headers.get('Retry-After','3')); await asyncio.sleep(min(delay,30)); continue
                if r.status_code>=500:
                    await asyncio.sleep(min(2**attempt,16)); continue
                r.raise_for_status()
                return r.json() if r.content else {}
            except (httpx.HTTPError, ValueError) as e:
                last=e; await asyncio.sleep(min(2**attempt,16))
        raise RuntimeError(f'TMS request failed after retries: {last or path}')
    async def list_ndrs(self, status='open', per_page=50):
        page=1; items=[]
        while page:
            data=await self.request('GET','/v1/ndr',params={'status':status,'page':page,'per_page':per_page})
            items.extend(data.get('items',data.get('ndr_events',data.get('data',[]))))
            page=data.get('next_page')
        return items
    async def shipment(self, awb): return await self.request('GET',f'/v1/shipments/{awb}')
    async def write(self, awb, action, payload, idem):
        paths={'reattempt':'reattempt','address':'address','prepaid':'payment-mode','rto':'rto','optout':'opt-out'}
        body={'mode':'prepaid'} if action=='prepaid' else ({} if action=='optout' else payload)
        return await self.request('POST',f'/v1/shipments/{awb}/{paths[action]}',json=body,idem=idem)
    async def pincode(self, pin): return await self.request('GET',f'/v1/pincodes/{pin}')
