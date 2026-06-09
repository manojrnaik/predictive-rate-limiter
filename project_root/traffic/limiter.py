# project_root/traffic/limiter.py
import asyncio
import time
import uuid
import tiktoken
from project_root.traffic.schemas import RateLimitedTask, ThrottlingReport

class DistributedTokenBucketLimiter:
    def __init__(self, max_tpm_capacity: int, leak_rate_per_sec: float):
        self.max_tpm_capacity = max_tpm_capacity
        self.leak_rate_per_sec = leak_rate_per_sec
        
        # Internal state metrics for token tracking
        self.current_bucket_tokens = 0
        self.last_leak_time_epoch = time.time()
        self.encoder = tiktoken.get_encoding("cl100k_base")

    def _leak_tokens(self) -> None:
        """Calculates how many tokens have timed out and cleared from the bucket."""
        now = time.time()
        elapsed_seconds = now - self.last_leak_time_epoch
        tokens_to_remove = elapsed_seconds * self.leak_rate_per_sec
        
        # Deduct used tokens from the bucket, but never drop below zero
        self.current_bucket_tokens = max(0, int(self.current_bucket_tokens - tokens_to_remove))
        self.last_leak_time_epoch = now

    async def secure_traffic_clearance(self, task: RateLimitedTask) -> ThrottlingReport:
        # Step 1: Count exact token footprints before executing any network calls
        task.estimated_tokens = len(self.encoder.encode(task.payload_text))
        
        was_delayed = False
        delay_duration = 0.0

        # Step 2: Continuously evaluate bucket capacity boundaries
        while True:
            self._leak_tokens()
            
            # Check if the token footprint fits within the available bucket space
            if self.current_bucket_tokens + task.estimated_tokens <= self.max_tpm_capacity:
                # Accept task, fill bucket space, and proceed
                self.current_bucket_tokens += task.estimated_tokens
                break
            else:
                # Step 3: Apply backpressure—calculate a smart wait time instead of spinning blindly
                was_delayed = True
                excess_tokens = (self.current_bucket_tokens + task.estimated_tokens) - self.max_tpm_capacity
                calculated_wait = max(0.1, excess_tokens / self.leak_rate_per_sec)
                delay_duration += calculated_wait
                
                print(f"[BACKPRESSURE ALERT] Task '{task.task_id}' ({task.estimated_tokens} tokens) exceeds rate limit. Throttling for {calculated_wait:.2f}s...")
                await asyncio.sleep(calculated_wait)

        return ThrottlingReport(
            task_id=task.task_id,
            was_delayed=was_delayed,
            delay_duration_sec=delay_duration,
            current_bucket_level=self.current_bucket_tokens,
            execution_status="PROCEEDED"
        )

# Simulation of a high-traffic surge
async def main_surge_simulation():
    # Configure a tiny test bucket capacity to trigger limits instantly
    traffic_governor = DistributedTokenBucketLimiter(max_tpm_capacity=150, leak_rate_per_sec=30.0)
    
    heavy_surge_list = [
        RateLimitedTask(task_id="task_A", payload_text="Analyze corporate tech guidelines and financial metrics profile."), # ~10 tokens
        RateLimitedTask(task_id="task_B", payload_text="Review system logs data parameters across cluster nodes " * 10), # ~90 tokens
        RateLimitedTask(task_id="task_C", payload_text="Verify all configuration databases match target guidelines specifications." * 8) # ~80 tokens
    ]

    print("Launching dynamic traffic queue...")
    execution_tasks = [traffic_governor.secure_traffic_clearance(task) for task in heavy_surge_list]
    
    # Run all traffic ingestion simultaneously
    results = await asyncio.gather(*execution_tasks)
    
    print("\n--- FINAL TRAFFIC REPORT ---")
    for report in results:
        print(f"Task: {report.task_id} | Delayed? {report.was_delayed} | Total Wait Time: {report.delay_duration_sec:.2f}s | Bucket Tokens: {report.current_bucket_level}")

if __name__ == "__main__":
    asyncio.run(main_surge_simulation())
