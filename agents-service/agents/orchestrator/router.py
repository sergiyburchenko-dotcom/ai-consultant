"""Intent routing — keyword + LLM-based agent selection."""
import json
import re
from typing import Dict, List, Optional, Tuple

from shared.llm_client import llm_client
from shared.logging import get_logger
from agents.orchestrator.config import SPECIALIST_AGENTS, AgentEndpoint
from agents.orchestrator.system_prompt import ORCHESTRATOR_SYSTEM_PROMPT

logger = get_logger(__name__)


class IntentRouter:
    """
    Routes user queries to the appropriate specialist agent.

    Two-stage approach:
    1. Keyword matching (fast, deterministic) — used for obvious cases
    2. LLM-based classification (flexible) — used for ambiguous queries
    """

    def __init__(self):
        self.agents = SPECIALIST_AGENTS
        self._keyword_index = self._build_keyword_index()

    def _build_keyword_index(self) -> Dict[str, str]:
        """Build keyword → agent_domain lookup."""
        index = {}
        for agent in self.agents:
            for kw in agent.keywords:
                index[kw.lower()] = agent.domain
        return index

    async def route(self, query: str) -> Tuple[AgentEndpoint, float, str]:
        """
        Determine which agent should handle this query.

        Returns: (agent, confidence, reasoning)
        """
        # Stage 1: keyword matching (fast, deterministic)
        keyword_match, kw_score = self._keyword_match(query)

        # Skip LLM classification if keyword match is strong enough (score >= 3)
        if keyword_match and kw_score >= 3:
            agent = self._get_agent(keyword_match)
            logger.info("route_keyword_fast", agent=keyword_match, score=kw_score)
            return agent, 0.9, f"Keyword fast-path (score={kw_score})"

        # Stage 2: LLM classification (only for ambiguous queries)
        llm_match, llm_conf, llm_reasoning = await self._llm_classify(query)

        # Combine signals
        if keyword_match and llm_match == keyword_match:
            # Both agree — high confidence
            agent = self._get_agent(keyword_match)
            return agent, 0.95, f"Keyword + LLM agree: {kw_score} + '{llm_reasoning}'"

        if llm_match:
            # Use LLM result
            agent = self._get_agent(llm_match)
            return agent, llm_conf, f"LLM: {llm_reasoning}"

        if keyword_match:
            agent = self._get_agent(keyword_match)
            return agent, 0.7, f"Keyword match (score={kw_score})"

        # Fallback to FAQ
        agent = self._get_agent("faq")
        return agent, 0.3, "No clear match, using FAQ as fallback"

    def _keyword_match(self, query: str) -> Tuple[Optional[str], int]:
        """Score each agent based on keyword overlap.

        Rules (P3-S2): ignore words shorter than 3 chars (particles like
        'в', 'є', 'чи' substring-match everywhere); match only keyword ->
        word direction so inflections hit ('факультет' in 'факультети')
        without reverse noise ('в' in 'вступ'). Multi-word keywords are
        handled by the bigram pass below. Ties break by agent priority.
        """
        query_lower = query.lower()
        # Tokenize
        words = re.findall(r"\b\w+\b", query_lower)

        scores: Dict[str, int] = {a.domain: 0 for a in self.agents}

        for word in words:
            if len(word) < 3:
                continue
            for kw, domain in self._keyword_index.items():
                if " " in kw:
                    continue
                if kw in word:
                    scores[domain] += 1

        # Also check bigrams
        for i in range(len(words) - 1):
            bigram = f"{words[i]} {words[i+1]}"
            for kw, domain in self._keyword_index.items():
                if " " in kw and kw in bigram:
                    scores[domain] += 2

        if not scores or max(scores.values()) == 0:
            return None, 0

        priority = {a.domain: a.priority for a in self.agents}
        best_domain = max(scores, key=lambda d: (scores[d], priority.get(d, 0)))
        return best_domain, scores[best_domain]

    async def _llm_classify(self, query: str) -> Tuple[Optional[str], float, str]:
        """Use LLM to classify the query."""
        try:
            response = await llm_client.chat(
                messages=[
                    {"role": "system", "content": ORCHESTRATOR_SYSTEM_PROMPT},
                    {"role": "user", "content": query},
                ],
                temperature=0.1,
                max_tokens=200,
            )

            content = response["choices"][0]["message"]["content"].strip()

            # Extract JSON
            json_match = re.search(r"\{.*\}", content, re.DOTALL)
            if not json_match:
                return None, 0.0, "No JSON in LLM response"

            data = json.loads(json_match.group(0))
            agent = data.get("agent", "faq")
            confidence = float(data.get("confidence", 0.5))
            reasoning = data.get("reasoning", "")

            if agent not in [a.domain for a in self.agents]:
                agent = "faq"
                confidence = 0.3

            return agent, confidence, reasoning

        except Exception as e:
            logger.error("llm_classify_failed", error=str(e))
            return None, 0.0, str(e)

    def _get_agent(self, domain: str) -> AgentEndpoint:
        for agent in self.agents:
            if agent.domain == domain:
                return agent
        # Fallback
        return self.agents[0]


intent_router = IntentRouter()
