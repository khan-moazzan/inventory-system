import json

import httpx

from backend.config import pixelCount


class MockWled:
    def __init__(self):
        self.segment = {"id": 0, "start": 0, "stop": pixelCount, "on": True, "frz": False}
        self.state = {"on": False, "seg": [self.segment]}
        self.pixels = ["000000"] * pixelCount

    def handle(self, request):
        if request.method == "GET" and request.url.path == "/json":
            info = {"leds": {"count": len(self.pixels)}}
            return httpx.Response(200, json={"info": info, "state": self.state})

        if request.method == "POST" and request.url.path == "/json/state":
            update = json.loads(request.content)
            self.state["on"] = update["on"]
            segment = update["seg"]
            self.segment["frz"] = "i" in segment
            if "i" in segment:
                data = segment["i"]
                for index in range(0, len(data), 3):
                    start, stop, color = data[index:index + 3]
                    self.pixels[start:stop] = [color] * (stop - start)
            else:
                self.pixels = ["000000"] * pixelCount
            return httpx.Response(200, json={"success": True})

        return httpx.Response(404)
