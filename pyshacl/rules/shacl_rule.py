# -*- coding: utf-8 -*-
from decimal import Decimal
from typing import TYPE_CHECKING, Optional, Sequence

from rdflib import RDF, Literal

from pyshacl.consts import SH_condition, SH_deactivated, SH_order
from pyshacl.errors import RuleLoadError
from pyshacl.pytypes import RDFNode, SHACLExecutor

if TYPE_CHECKING:
    from rdflib.term import URIRef

    from pyshacl.pytypes import GraphLike

RDF_first = RDF.first


class SHACLRuleCondition(object):
    __slots__ = ("rule", "cond_shape")

    def __init__(self, rule, cond_shape):
        self.rule = rule
        self.cond_shape = cond_shape

    def get_focus_nodes(self, data_graph):
        pass

    def validate_condition(self, executor, data_graph, focus_node):
        return self.cond_shape.validate(executor, data_graph, focus=focus_node)


class SHACLRule(object):
    __slots__ = ("executor", "shape", "node", "iterate", "_deactivated")

    def __init__(self, executor: SHACLExecutor, shape, rule_node, iterate=False):
        """
        :param executor:
        :type executor: SHACLExecutor
        :param shape:
        :type shape: Shape
        :param rule_node:
        :type rule_node: rdflib.Identifier
        """
        super(SHACLRule, self).__init__()
        self.executor = executor
        self.shape = shape
        self.node = rule_node
        self.iterate = iterate

        deactivated_nodes = list(self.shape.sg.objects(self.node, SH_deactivated))
        self._deactivated = len(deactivated_nodes) > 0 and bool(deactivated_nodes[0])

    @property
    def deactivated(self):
        pass

    @property
    def order(self) -> Decimal:
        pass

    def get_conditions(self):
        shapes_graph_g = self.shape.sg.graph
        cond_nodes = list(shapes_graph_g.objects(self.node, SH_condition))
        conditions = []
        for c in cond_nodes:
            # test_me = list(self.shape.sg.graph.predicate_objects(c))
            # check if this is a rdf:list
            first_nodes = list(shapes_graph_g.objects(c, RDF_first))
            if len(first_nodes) > 0:
                for c_item in shapes_graph_g.items(c):
                    try:
                        cond_shape = self.shape.sg.lookup_shape_from_node(c_item)
                    except (AttributeError, KeyError):
                        raise RuleLoadError(
                            "A SHACL Rule Condition must be an existing well-formed SHACL Shape.",
                            "https://www.w3.org/TR/shacl-af/#condition",
                        )
                    condition = SHACLRuleCondition(self, cond_shape)
                    conditions.append(condition)
            else:
                try:
                    cond_shape = self.shape.sg.lookup_shape_from_node(c)
                except (AttributeError, KeyError):
                    raise RuleLoadError(
                        "A SHACL Rule Condition must be an existing well-formed SHACL Shape.",
                        "https://www.w3.org/TR/shacl-af/#condition",
                    )
                condition = SHACLRuleCondition(self, cond_shape)
                conditions.append(condition)
        return conditions

    def filter_conditions(self, focus_nodes: Sequence[RDFNode], data_graph):
        conditions = self.get_conditions()
        applicable_focus_nodes = []
        for f in focus_nodes:
            not_applicable = False
            for c in conditions:
                _conforms, _reports = c.validate_condition(self.executor, data_graph, f)
                not_applicable = not_applicable or not (_conforms)
            if not not_applicable:
                applicable_focus_nodes.append(f)
        return applicable_focus_nodes

    def apply(
        self,
        data_graph: 'GraphLike',
        focus_nodes: Optional[Sequence[RDFNode]] = None,
        target_graph_identifier: Optional['URIRef'] = None,
    ):
        raise NotImplementedError()
