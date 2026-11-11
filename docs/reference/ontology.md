# Ontology reference

<!-- Generated from ontology/source. Do not edit by hand. -->

This page lists the processkit ontology, version 1.0.0. It is generated from the
same source as the registry `ontology-registry.json` and the concept schemas.

## Concepts

The ontology has 90 concepts: 20 T (foundational concept), 22 P (primitive), 24
D (discriminator), 24 C (composition). processkit stores, validates, and serves
concepts on the definition side. Concepts on the instance side are vocabulary
that definitions may name; processkit does not store them.

Schema forms: `closed-schema` is a closed schema of a stored item, published
under `https://schemas.projectious.work/processkit/v1/concepts/`. `fragment` and
`vocabulary-fragment` are reusable sub-schemas, published under
`https://schemas.projectious.work/processkit/v1/fragments/`. The column "Parent
or parts" shows the parent primitive of a discriminator and the parts of a
composition.

| Concept | Class | Side | Parent or parts | Schema form | Description |
| --- | --- | --- | --- | --- | --- |
| Cardinality | T | definition | - | fragment | The number of items that may stand on each side of a relation. |
| Composition | T | definition | - | fragment | The assembly of an item from other named items. |
| Constraint | T | definition | - | fragment | A rule that content or work must satisfy, with the severity of a violation. |
| Guard | T | definition | - | fragment | A condition that must hold before a Transition or a Gate lets work pass. |
| Identity | T | definition | - | fragment | The typed name by which one item refers to another: its kind, its optional namespace, and its name. |
| Immutability | T | definition | - | fragment | The rule that says whether an item may change after it is accepted. |
| Inheritance | T | definition | - | fragment | The derivation of a definition from a base definition that it extends or replaces. |
| Interface | T | definition | - | fragment | The named inputs and outputs through which something is used. |
| Labeling | T | definition | - | fragment | The selectable key and value pairs by which items are grouped and found. |
| Lifecycle | T | definition | - | fragment | The stage of a definition between its proposal and its retirement. |
| Ownership | T | definition | - | fragment | The accountable person, role, or team of an item. |
| Provenance | T | definition | - | fragment | The origin of an item: where it came from and what it was derived from. |
| Schema | T | definition | - | fragment | The formal description of the shape that content must have. |
| State | T | definition | - | fragment | A named condition that an item of work can be in. |
| StateMachine | T | definition | - | fragment | A set of States with an initial State and the Transitions allowed between them. |
| Transition | T | definition | - | fragment | An allowed move from one State to another, optionally protected by a Guard. |
| Uniqueness | T | definition | - | fragment | The rule that says which values must not repeat, and within which scope. |
| ValidationMode | T | definition | - | fragment | The strictness with which a rule is applied: enforced, reported, or switched off. |
| Versioning | T | definition | - | fragment | The semantic version that tells readers how a definition has changed. |
| Visibility | T | definition | - | fragment | The audience of an item, expressed only through labels and access control. |
| Actor | P | instance | - | vocabulary-fragment | A person, agent, or system that acts. |
| Artifact | P | definition | - | closed-schema | A document or another product of work. processkit stores an Artifact only when it is a governance document. |
| Binding | P | definition | - | closed-schema | A typed relation between a subject and a target, stored as an item. |
| Capability | P | definition | - | closed-schema | Something that a role, a skill, or a service is able to do. |
| Channel | P | definition | - | closed-schema | A path over which people and agents exchange messages. |
| Command | P | instance | - | vocabulary-fragment | A request to carry out one action. |
| Container | P | definition | - | closed-schema | An organizational scope that owns items and acts as their namespace. |
| Event | P | instance | - | vocabulary-fragment | Something that happened at a point in time. |
| Gate | P | definition | - | closed-schema | A checkpoint that work passes only when its conditions hold. |
| Location | P | definition | - | closed-schema | A place, physical or logical, where work happens or where something is kept. |
| Note | P | instance | - | vocabulary-fragment | A short free-text remark that someone attaches to work. |
| Outcome | P | instance | - | vocabulary-fragment | The result that a piece of work achieved. |
| Policy | P | definition | - | closed-schema | A binding rule that says what must or must not be done. |
| Proposition | P | instance | - | vocabulary-fragment | A statement about the world or the work that may be true or false. |
| Queue | P | definition | - | closed-schema | An ordered place where work waits until someone takes it. |
| Record | P | instance | - | vocabulary-fragment | A lasting account of something that was done, decided, or observed. |
| Recurrence | P | definition | - | closed-schema | A rule that says when something repeats. |
| Resource | P | definition | - | closed-schema | Something that work uses or consumes, such as a tool, a budget, or an environment. |
| Role | P | definition | - | closed-schema | A named set of responsibilities that a person or an agent can hold. |
| Skill | P | definition | - | closed-schema | A packaged set of instructions that tells an agent how to do one kind of task. |
| Specification | P | definition | - | closed-schema | A precise statement of what something must be or do. |
| WorkItem | P | instance | - | vocabulary-fragment | A unit of work that someone plans, does, and finishes. |
| ART | D | definition | Container | closed-schema | A Container for an agile release train: a team of teams that plans and delivers together. |
| Assumption | D | instance | Proposition | vocabulary-fragment | A Proposition that is taken as true for planning until it is checked. |
| Belief | D | instance | Proposition | vocabulary-fragment | A Proposition that an actor holds to be true with a stated confidence. |
| Coordinate | D | definition | Location | closed-schema | A Location that is one point given by latitude and longitude. |
| Correlation | D | definition | Binding | closed-schema | A Binding that says two items are observed to vary together. |
| Dependency | D | definition | Binding | closed-schema | A Binding that says one item needs another. |
| Disposition | D | definition | Capability | closed-schema | A Capability that is a lasting tendency to behave in a certain way, such as a personality trait of an agent. |
| GeographicRegion | D | definition | Location | closed-schema | A Location that is a country or a subdivision of one. |
| Hierarchy | D | definition | Binding | closed-schema | A Binding that places an item below a parent of the same kind. |
| LogicalRegion | D | definition | Location | closed-schema | A Location that is a region of a technical system, such as a cloud region. |
| OwnershipLink | D | definition | Binding | closed-schema | A Binding that names the Role or Container that owns an item. |
| Portfolio | D | definition | Container | closed-schema | A Container that groups the investments of an organization. |
| Position | D | definition | Binding | closed-schema | A Binding that places a Role in a Container. |
| Project | D | definition | Container | closed-schema | A Container for a piece of work with a planned end. |
| ProvenanceLink | D | definition | Binding | closed-schema | A Binding that names the item from which another item was derived. |
| RelatedTo | D | definition | Binding | closed-schema | A Binding that links two items without a stronger meaning. |
| Risk | D | instance | Proposition | vocabulary-fragment | A Proposition about an uncertain event that would harm the work if it happened. |
| Scope | D | definition | Container | closed-schema | A Container that sets the boundary of one piece of planned work. |
| Site | D | definition | Location | closed-schema | A Location that is one building or campus with a postal address. |
| Team | D | definition | Container | closed-schema | A Container for a long-lived group of people that owns work. |
| Timezone | D | definition | Location | closed-schema | A Location that is a time zone. |
| ValueStream | D | definition | Container | closed-schema | A Container for the steps that deliver one kind of value to a customer. |
| WSJFEstimate | D | instance | Proposition | vocabulary-fragment | A Proposition that estimates the cost of delay and the size of a job, for ranking by weighted shortest job first. |
| WorldFact | D | instance | Proposition | vocabulary-fragment | A Proposition that was observed to be true in the world. |
| Archive | C | instance | Record, Location, Immutability | vocabulary-fragment | A set of Records that is kept unchanged after the work has ended. |
| ChannelSpecification | C | definition | Specification, Channel, Identity, Visibility, Labeling | closed-schema | A Specification of how a Channel is used and who its audience is. |
| DecisionRecord | C | definition | Artifact, Proposition, Provenance, Immutability | closed-schema | The lasting account of one decision: its context, the options that were considered, and the outcome. |
| Discussion | C | instance | Note, Actor, Channel | vocabulary-fragment | An exchange of Notes between Actors on one topic. |
| EvaluationRun | C | instance | TestSpecification, Measurement, Outcome | vocabulary-fragment | One execution of a TestSpecification with its Measurements and its Outcome. |
| GateSpecification | C | definition | Specification, Gate, Guard, Constraint, ValidationMode, Identity | closed-schema | A Specification of the conditions and the evidence that a Gate asks for. |
| GoalSpecification | C | definition | Specification, Outcome, Measurement, Ownership, Lifecycle | closed-schema | A Specification of a goal and of the measures that show whether it is reached. |
| Iteration | C | instance | WorkItem, Recurrence, Team | vocabulary-fragment | A short, fixed period in which a team completes a set of WorkItems. |
| LogEntry | C | instance | Event, Record | vocabulary-fragment | One dated line in a log that records an Event. |
| Measurement | C | instance | Record, Outcome | vocabulary-fragment | One measured value of a metric at a point in time. |
| Migration | C | definition | Specification, Versioning, Provenance | closed-schema | A definition of the steps that move content from one version of a Specification to the next. |
| ProcessSpecification | C | definition | Specification, StateMachine, Role, Gate, WorkItem | closed-schema | A Specification of a process: its steps, roles, states, and gates. |
| ProgramIncrement | C | instance | Iteration, ART | vocabulary-fragment | A fixed planning period of several Iterations in which an ART delivers together. |
| QueueSpecification | C | definition | Specification, Queue, WorkItem, Identity, State | closed-schema | A Specification of what a Queue admits and in which order work leaves it. |
| Release | C | instance | Artifact, Versioning, Record | vocabulary-fragment | A version of a product that was made available to its users. |
| Roadmap | C | definition | ScopePlan, Release, Composition, Ownership, Lifecycle | closed-schema | An ordered view of the ScopePlans and Releases that an organization intends to deliver. |
| RoleSpecification | C | definition | Specification, Role, Capability, Identity, Cardinality, Composition | closed-schema | A Specification of how a Role is filled: how many holders it has and what they must be able to do. |
| ScheduleSpecification | C | definition | Specification, Recurrence, Identity, Ownership | closed-schema | A Specification of when recurring work takes place. |
| SchemaSpecification | C | definition | Specification, Schema, Versioning, Uniqueness, Immutability | closed-schema | A Specification of the shape of a kind of content, given as a Schema. |
| ScopePlan | C | definition | Scope, WorkItem, Composition, Identity, Ownership, Lifecycle | closed-schema | A plan that lists the work inside one Scope. |
| Service | C | definition | Capability, Resource, Interface, Ownership, Versioning, Lifecycle, Composition | closed-schema | A Capability that an owner offers to others through a stated Interface. |
| TeamMember | C | instance | Actor, Team, Role, Position | vocabulary-fragment | An Actor who holds a Role in a Team. |
| TestSpecification | C | definition | Specification, Outcome, Identity, ValidationMode | closed-schema | A Specification of the checks that show whether something meets its requirements. |
| WorkItemTemplate | C | definition | WorkItem, StateMachine, State, Transition, Labeling | closed-schema | A reusable definition of a type of WorkItem: its states, its transitions, and its labels. |

## Relation types

A relation is stored as a Binding that names its relation type in
`spec.relation`. The endpoint `*` is any item on the definition side;
`principal` is a user or a group.

| Relation type | Discriminator | Direction | Subject | Target | Excluded | Cardinality | Inverse | Scope |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| correlation | Correlation | symmetric | * | * | - | many-to-many | correlation | no |
| dependency | Dependency | directed | * | * | - | many-to-many | required-by | no |
| grants-role | - | directed | principal | Role | - | many-to-many | granted-by | yes |
| hierarchy | Hierarchy | directed | * | * | Container | many-to-one | contains | no |
| ownership-link | OwnershipLink | directed | * | Role, Container | - | many-to-one | owns | no |
| position | Position | directed | Role | Container | - | many-to-many | has-position | no |
| provenance-link | ProvenanceLink | directed | * | * | - | many-to-many | source-of | no |
| related-to | RelatedTo | symmetric | * | * | - | many-to-many | related-to | no |
