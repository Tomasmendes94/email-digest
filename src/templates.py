# LOGIC:
# This dictionary maps the "id" sent by Cloud Scheduler to specific instructions.

DIGEST_TEMPLATES = {
    "social": {
        "subject_prefix": "[Weekly Plans]",
        "prompt": """
            Find 5 cool cultural or outdoor events happening this weekend (Fri-Sun) in Odivelas and Lisbon. 
            Focus on street markets, live music, or tech meetups. 
            Ensure events are actually happening this specific weekend.
        """
    },
    "finance": {
        "subject_prefix": "[Money Watch]",
        "prompt": """
            Summarize the most important financial news affecting the Eurozone and Portugal this week. 
            Look for updates on Euribor rates, Portuguese tax changes (IRS/IRC), and major tech stock movements. 
            Tone: Professional, concise, and actionable.
        """
    },
    "music": {
        "subject_prefix": "[Sound Check]",
        "prompt": """
            Find 3 new album releases or singles from Portuguese indie artists or global rock bands released in the last 7 days.
            Also check for concert announcements in Lisbon for the coming month.
        """
    },
    "hermes": {
        "type": "tracker",
        "subject_prefix": "[Hermès Alert]",
        "url": "https://www.hermes.com/pt/en/category/leather-goods/bags-and-clutches/",
        "prompt": """
            You are formatting an email alert about NEW products just spotted on the Hermès website.
            Create a beautiful, clean HTML email listing each new product with its name, color, price, and a direct link.
            Use elegant, minimal styling. Group by product name if there are color variants.
            Add a short excited intro line. Keep it concise and scannable.
        """
    }
}