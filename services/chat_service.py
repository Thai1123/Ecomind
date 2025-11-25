class ChatService:
    def __init__(self, client, model):
        self.client = client
        self.model = model

    def send_message(self, system_prompt, user_message):
        if not self.client:
            raise ValueError("Chatbot chưa được cấu hình.")

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            temperature=0.7,
            max_tokens=500,
        )
        return response.choices[0].message.content

