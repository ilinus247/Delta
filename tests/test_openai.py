"""The official SDK is exercised over an in-process transport with no network."""
import json
import os
from unittest.mock import patch
import unittest

from delta.experiment import Config
from delta.research import OpenAIResearch, TOOLS

try:
    import httpx
    import openai
except ImportError:
    httpx = openai = None


@unittest.skipUnless(openai,"requires official OpenAI SDK")
class OpenAITests(unittest.TestCase):
    def request(self):
        return dict(model="gpt-6-luna",input=[{"role":"user","content":"Research fixture"}],tools=TOOLS,
                    parallel_tool_calls=False,max_output_tokens=128,truncation="disabled",store=False,
                    reasoning={"effort":"low"},include=["reasoning.encrypted_content"],service_tier="default")

    def fixture(self,transport):
        with patch.dict(os.environ,{"OPENAI_API_KEY":"offline-test-key"}):
            model=OpenAIResearch(Config())
        client=httpx.Client(transport=httpx.MockTransport(transport))
        self.addCleanup(client.close)
        model.client=openai.OpenAI(api_key="offline-test-key",http_client=client,max_retries=0)
        return model

    def test_usage_and_function_call_shape(self):
        def send(request):
            wire=json.loads(request.content)
            self.assertEqual(request.url.path,"/v1/responses")
            self.assertFalse(wire["store"])
            self.assertEqual(wire["max_output_tokens"],128)
            return httpx.Response(200,json=dict(object="response",id="resp_fixture",created_at=1,status="completed",
                model="gpt-6-luna",output=[dict(type="function_call",id="fc_fixture",call_id="call_fixture",
                name="budget",arguments="{}")],usage=dict(input_tokens=12,output_tokens=7,
                total_tokens=19,input_tokens_details={"cached_tokens":0,"cache_write_tokens":0},output_tokens_details={"reasoning_tokens":2})))
        model=self.fixture(send)
        body,cost,it,ot=model.respond(self.request())
        self.assertEqual(body["output"][0]["call_id"],"call_fixture")
        self.assertEqual((it,ot),(12,7))
        self.assertLess(cost,model.ceiling())

    def test_rate_limit_is_not_invisibly_retried(self):
        attempts=[]
        def send(request):
            attempts.append(1)
            return httpx.Response(429,json={"error":{"message":"fixture rate limit"}})
        body,cost,_,_=self.fixture(send).respond(self.request())
        self.assertEqual(body["status"],429)
        self.assertIsNone(cost)
        self.assertEqual(len(attempts),1)
