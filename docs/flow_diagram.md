# Flow diagram

One run of this graph is one phone call. Every box is a LangGraph node with the same name in
`app/graph.py`, and dashed arrows are conditional routes.

![Flow of one call through the three agents](flow_diagram.png)

The three agents are blue. Colours and layout come from `flow_diagram.dot`.

If any node raises an error (model, database or a bug), `app/calls.py` catches it in one place:
nothing is confirmed, the slot stays held, the customer hears an apology and a person gets the case.
