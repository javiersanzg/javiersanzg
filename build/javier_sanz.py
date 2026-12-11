from dataclasses import dataclass, field


@dataclass
class JavierSanz:
    """Applied AI for business: LLM systems, agents, and the evals that decide when they are ready."""

    focus: tuple = ("LLM systems", "agents", "evaluations")
    builds: dict = field(default_factory=lambda: {
        "Perfect Brain": "personal AI system for memory, retrieval and knowledge",
        "Prompt-Master": "requests into prompts and execution contracts",
        "Expert Researcher": "multi-agent research with golden-set evaluation",
    })

    def ready_for_real_use(self, system) -> bool:
        return all(check(system) for check in self.evals) and system.passes_regressions()

    def remember(self, event):
        memory = self.brain.distill(event)
        return self.brain.write(memory, rules=self.write_rules, checked=True)

    def retrieve(self, question: str):
        hits = self.brain.search(question, k=8)
        return [h for h in hits if h.governing and not h.retired]

    def research(self, topic: str):
        agents = [Agent(role) for role in ("scout", "reader", "critic", "writer")]
        sources = [s for s in gather(topic, agents) if s.quality >= self.source_bar]
        return synthesize(sources, golden_set=self.golden_set)

    def prompt(self, request: str):
        contract = PromptMaster.compile(request)
        assert contract.gates_pass(), "deterministic gates first"
        return contract

    def ship(self, system):
        while not self.ready_for_real_use(system):
            system = system.improve(feedback=self.evaluate(system))
        return deploy(system)


if __name__ == "__main__":
    me = JavierSanz()
    for name, what in me.builds.items():
        print(f"{name}: {what}")
