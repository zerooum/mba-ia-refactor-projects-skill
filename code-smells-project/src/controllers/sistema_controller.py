class SistemaController:
    def __init__(self, sistema):
        self.sistema = sistema

    def contagens(self) -> dict:
        return self.sistema.contagens()

    def resetar(self) -> None:
        self.sistema.resetar()
