from models.constantes import VERSAO_API


class SistemaController:
    def __init__(self, repo, ambiente):
        self.repo = repo
        self.ambiente = ambiente

    def saude(self):
        """Estado do serviço; `ok` False quando o banco não responde."""
        contagens = self.repo.contagens()
        if contagens is None:
            return {"ok": False}
        return {"ok": True, "counts": contagens, "versao": VERSAO_API, "ambiente": self.ambiente}

    def resetar_banco(self):
        self.repo.resetar()
