import torch
from transformers import AutoModelForCausalLM, AutoTokenizer

# Switching to a stable, CPU-friendly model
model_id = "HuggingFaceTB/SmolLM2-360M-Instruct"

device = "cuda" if torch.cuda.is_available() else "cpu"
print(f"Using device: {device}")

tokenizer = AutoTokenizer.from_pretrained(model_id)
model = AutoModelForCausalLM.from_pretrained(
    model_id, 
    dtype=torch.float32, 
    device_map="auto"
)

content = """The increase in global temperatures has led to more frequent and severe weather events, posing a significant threat to ecosystems and human societies. One of the major impacts of climate change is the rise in sea levels, which results from the melting of polar ice caps and glaciers. Coastal areas are particularly vulnerable, as they face higher risks of flooding, storm surges, and erosion. Additionally, the warming atmosphere can hold more moisture, leading to intense and unpredictable precipitation patterns. This variability can cause both severe droughts and devastating floods, affecting agricultural productivity and water resources.

The effects of climate change are widespread, influencing not only the environment but also the socio-economic stability of communities. For example, changing weather patterns can disrupt food supply chains, increase the prevalence of diseases, and force people to migrate from their homes. To mitigate these effects, countries are investing in adaptive infrastructure, developing early warning systems, and implementing policies to reduce greenhouse gas emissions. The collaboration between governments, scientists, and communities is crucial to building resilience against the adverse impacts of climate change. By taking proactive measures, societies can better prepare for the challenges posed by a changing climate and work towards a more sustainable future. 
Amid rising tensions over cybersecurity, a major data breach has compromised the personal information of millions of users. The breach, which affected a leading social media platform, exposed names, email addresses, and phone numbers of over 100 million users. "This incident underscores the urgent need for stronger cybersecurity measures and better data protection practices," said Jane Smith, a cybersecurity expert at TechSecure. The company has since apologized and promised to enhance its security protocols, but the breach has sparked widespread concern among users and privacy advocates. In response, regulatory bodies are calling for stricter oversight and more robust data protection regulations to prevent future incidents.
The breach has also reignited debates over the responsibility of tech companies in safeguarding user data. Critics argue that companies prioritize profit over privacy, often neglecting essential security measures. There is growing support for legislation that would hold companies accountable for data breaches and impose hefty fines for non-compliance. Meanwhile, users are advised to take proactive steps to protect their personal information, such as using strong passwords, enabling two-factor authentication, and regularly monitoring their accounts for suspicious activity. As the digital landscape evolves, ensuring the security and privacy of personal data remains a critical challenge for both individuals and organizations.
The global push for renewable energy took a significant step forward this year with the announcement of a groundbreaking offshore wind farm project off the coast of Scotland. The project, expected to be one of the largest in the world, will generate enough electricity to power over two million homes. "This is a landmark development in our transition to clean energy," said Angus Robertson, Scotland's Cabinet Secretary for the Constitution, External Affairs, and Culture. The wind farm, slated for completion in 2027, is part of Scotland's ambitious plan to achieve net-zero carbon emissions by 2045.
Notably, the project will also create thousands of jobs in construction, maintenance, and associated industries, providing a significant boost to the local economy. The wind farm will feature state-of-the-art turbines designed to withstand harsh marine conditions and maximize energy output. Environmental groups have welcomed the announcement, highlighting the project's potential to reduce reliance on fossil fuels and lower greenhouse gas emissions. However, some local communities and fishermen have expressed concerns about the impact on marine life and fishing activities. To address these issues, the project developers have committed to comprehensive environmental assessments and ongoing consultations with stakeholders."""

messages = [
    {"role": "system", "content": "Summarize the following text in 2-3 sentences."},
    {"role": "user", "content": content}]

prompt = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
inputs = tokenizer(prompt, return_tensors="pt").to(device)

outputs = model.generate(
    **inputs, 
    max_new_tokens=128, 
    do_sample=True, 
    temperature=0.7,
    repetition_penalty=1.1,
    pad_token_id=tokenizer.eos_token_id
)

response = tokenizer.decode(outputs[0][inputs['input_ids'].shape[-1]:], skip_special_tokens=True)
print('\nResponse:', response)