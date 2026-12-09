"""Standard direct API prices in nanodollars per token."""
from dataclasses import dataclass


@dataclass(frozen=True)
class ModelPrice:
    context: int
    max_output: int
    input: int
    cached: int
    output: int
    long_threshold: int = 272_000

    def reserve(self, output_limit, cache):
        # Bound the entire admitted server context, including hidden framing. Never
        # budget against a tokenizer estimate or assume any cache hits.
        input_ceiling = self.input*2
        if cache:
            input_ceiling = input_ceiling*5//4
        return self.context*input_ceiling + output_limit*self.output*3//2

    def charge(self, usage, cache):
        def count(v):
            if type(v) is not int or v<0:
                raise ValueError("Invalid token usage")
            return v

        inputs,outputs = count(usage["input_tokens"]),count(usage["output_tokens"])
        detail = usage.get("input_tokens_details") or {}
        reads = count(detail.get("cached_tokens",0))
        writes = count(detail.get("cache_write_tokens",0))
        split = detail.get("cache_write_tokens_details") or {}
        extended = count(split.get("ttl_12h_tokens",0))
        short = count(split.get("ttl_30m_tokens",writes-extended))
        if reads+writes>inputs or short+extended!=writes or extended or (writes and not cache):
            raise ValueError("Unexpected cache usage")
        # Missing write reporting would understate a cache-enabled bill.
        if cache and "cache_write_tokens" not in detail:
            raise ValueError("Cache-write usage is missing")
        long = inputs>self.long_threshold
        input_rate,cached_rate = self.input*(2 if long else 1),self.cached*(2 if long else 1)
        output_rate = self.output*3//2 if long else self.output
        amount = (inputs-reads-writes)*input_rate+reads*cached_rate+short*(input_rate*5//4)+outputs*output_rate
        return amount,inputs,outputs


PRICES = {
    "gpt-6-luna": ModelPrice(1_050_000,128_000,100,10,500),
    "gpt-6.1-terra": ModelPrice(1_050_000,128_000,1000,50,5000),
}
