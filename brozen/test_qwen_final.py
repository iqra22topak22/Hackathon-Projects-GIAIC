import subprocess

print("=== Final Qwen JSON Test ===")

prompt = """You are an AI Employee. Analyze this WhatsApp message and reply with ONLY valid JSON, no other text.

Message:
Hey, can you send me the invoice for last month? Also interested in your AI automation service. Price kya hai? aur demo kab de sakte ho?

Reply ONLY with this JSON:
{
  "priority": "high",
  "file_type": "whatsapp",
  "requires_approval": true,
  "plan_title": "Handle WhatsApp Invoice Request",
  "objective": "Send invoice and offer AI demo",
  "steps": ["Generate invoice", "Prepare pricing", "Draft reply", "Get approval"],
  "reasoning": "Client wants invoice and AI service info",
  "approval_reason": "Financial document and pricing"
}
"""

try:
    result = subprocess.run(
        ["qwen", "-p", prompt],
        capture_output=True,
        text=True,
        timeout=45,
        shell=True,
        encoding='utf-8'
    )

    print("Return code:", result.returncode)
    print("Stdout length:", len(result.stdout))
    print("\nRaw Output:")
    print(repr(result.stdout[:800]))

    if result.stdout.strip():
        print("\n✅ Qwen responded")
    else:
        print("\n❌ Empty response")

except Exception as e:
    print("Error:", str(e))