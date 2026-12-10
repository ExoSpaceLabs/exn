<div style="text-align: center;">
    <img alt="EXN logo" src="docs/images/exn_logo_transparent.png" width="256" />
</div>

# EXN — Modular Satellite Avionics Demonstration Platform

**EXN** is an ExoSpaceLabs project for building and validating a modular Earth-observation spacecraft architecture. It connects a spacecraft **on-board computer (OBC)**, Linux-based payload services, FPGA image/AI processing, and a Ground Station/HIL environment through a common **CCSDS Space Packet / ECSS PUS Revision C** interface.

EXN is both a practical integration demonstrator and the **single source of truth for its system architecture and component-to-component Interface Control Documents (ICDs)**. A component boundary is logical: PI-CAM and PI-COMMS have separate EXN interfaces even when deployed on the same Raspberry Pi. Internal CM7/CM4 IPC, PS/PL implementation, Linux process layouts and Ground daemon/UI design are owned in their respective component repositories; they are not separate EXN ICD contracts. See [interface ownership](docs/architecture.md#10-interface-ownership-and-change-control). This repository defines the system and its mission-visible interfaces; the [component repositories](#implementation-repositories) implement them.

## Logical system

```mermaid
flowchart LR
  GS["Ground Station / HIL<br/>commands, telemetry, payload reception"]

  subgraph OBC_NODE["STM32H755 control node"]
    OBC["OBC · APID 0x100<br/>spacecraft authority<br/>mission control and supervision"]
  end

  subgraph PI["Raspberry Pi 5 · Embedded Linux"]
    ANT["PI-COMMS · APID 0x103<br/>Antenna / Ground link"]
    CAM["PI-CAM · APID 0x101<br/>image acquisition and products"]
    PM["PI-MGMT · APID 0x104<br/>watchdog, recovery, updates"]
  end

  subgraph FPGA_NODE["FPGA processing node"]
    FPGA["FPGA · APID 0x102<br/>image and AI processing"]
  end

  GS <-->|"Ground link"| ANT
  ANT <-->|"TC uplink / OBC TM"| OBC
  OBC -->|"commands"| CAM
  OBC -->|"processing jobs"| FPGA
  OBC -->|"management"| PM
  PM -.->|"supervises"| CAM
  PM -.->|"supervises"| ANT
  CAM -.->|"objects"| FPGA
  FPGA -.->|"results"| CAM
  CAM -.->|"payload downlink"| ANT
  FPGA -.->|"payload downlink"| ANT
```

**Solid connections** represent command, supervision, and Ground-link relationships. **Dashed connections** represent service supervision or payload-data handoffs. They describe logical paths, not separate physical cables.

The OBC is **spacecraft authority**: it owns mission/platform state, command authorization, time, health supervision, fault detection/isolation/recovery (FDIR), and payload orchestration. Subordinate devices execute assigned work. This extends to future AOCS/ADCS, EPS and thermal controllers, even though those subsystems are not implemented in the current EXN stage.

The Pi hosts **two separately identified EXN mission components** on one computer: Camera (PI-CAM) and Antenna/Ground communications (PI-COMMS). Their object-transfer interface is an **EXN-owned component-to-component contract**, even if implemented with local IPC. PI-MGMT is an additional addressable supporting component, not a third primary mission role. The FPGA is a payload **processing** resource, not a second Ground-communications node.

The initial **bench interconnect uses no Ethernet switch**: GS↔Pi over Wi-Fi, STM32↔Pi over 3.3 V UART and STM32↔KV260 over USB CDC-ACM (KV260 USB-A host ↔ Nucleo CN13 device), and Pi↔KV260 over direct Gigabit Ethernet for image/result objects. See the [link ICD](docs/icd/inter-node-links.md) for connectors, framing and unresolved integration work.

See [system architecture](docs/architecture.md) for the physical deployment, authority model, extensibility and control/data-plane diagrams.

## How EXN works

**Commands follow OBC authority.** In the flight-like topology, Ground telecommands enter through the Pi Antenna service and reach the OBC. The OBC validates and authorizes operations, then directs Camera, FPGA, Antenna or PI-MGMT as needed. Ground/HIL can connect directly to an OBC or simulator without changing this logical authority model.

**Bulk payload bytes do not have to pass through the OBC.** Camera can capture an image, the FPGA can process it, and the chosen product can reach Ground through the Antenna service. The OBC decides *what* may be transferred and *where*, while the producing endpoint and Antenna move the bulk bytes.

**Housekeeping is spacecraft-wide.** The OBC maintains a cache of its own and registered subordinate endpoints' heartbeat and health telemetry (additional sensor structures are later-profile features), supervises missing devices, and records recovery decisions. Ground requests one System-HK snapshot with `TC[3,128]` and receives `TM[3,129]`; detailed operational flows are in [sequence diagrams](docs/diagrams.md).

**Mission interfaces use PUS Revision C.** Standard services handle verification, HK, events, time, monitoring and runtime parameters. Mission-specific services handle Camera configuration/acquisition, processing jobs, payload objects and software management. The [service profile](docs/services.md) defines their meaning and where they run. Its [high-level service map](docs/services.md#6-service-deployment-map) provides the service-by-endpoint view without crowding this introduction.

## P0 implementation baseline

The approved central P0 contract (DEC-01–17) was promoted to main in [PR #26](https://github.com/ExoSpaceLabs/exn/pull/26). Downstream implementation pins [interface revision `96e8cf2`](https://github.com/ExoSpaceLabs/exn/tree/96e8cf2e4b1696488e259adc81a2bee379ec66b7). The promotion tree passed host CI on both CCSDSPack release profiles; physical integration is not yet qualified. Follow the [P0 acceptance checklist](docs/p0-acceptance.md) and [implementation roadmap #19](https://github.com/ExoSpaceLabs/exn/issues/19). Do not introduce independent mission wire definitions in component repositories.

## Documentation guide

| Read this | For |
|---|---|
| [System architecture](docs/architecture.md) | Logical and physical deployment, spacecraft authority, control/data paths, transport and software composition |
| [Interaction diagrams](docs/diagrams.md) | Ground commands, System HK, fault recovery, acquisition, processing, downlink and updates |
| [PUS service profile and deployment map](docs/services.md) | Service purpose, ownership, standard vs mission-specific allocations |
| [Common component/service contract](docs/component-services.md) | Shared behavior, states, HK/recovery, time, transfer and software lifecycle |
| [Master ICD](docs/ICD.md) | CCSDS/PUS-C packet layout, APIDs, routing and wire rules |
| [Endpoint ICD index](docs/icd/README.md) | Ground, OBC, Camera, Antenna/PI-MGMT and FPGA-specific interfaces |
| [Component-to-component ICD](docs/icd/component-links.md) | Interfaces among logical components, including PI-CAM ↔ PI-COMMS Service 220 handoff on the same Pi |
| [Reference inter-device links](docs/icd/inter-node-links.md) | PC↔Pi Wi-Fi, OBC Pi UART + KV260 USB CDC control, direct Pi↔KV260 Ethernet, framing and recovery |
| [Hardware HK/sensors](docs/icd/hardware-sensors.md) | STM32H755, Raspberry Pi 5 and Kria K26/KV260 sensor IDs, units and availability |
| [Shared interface artifacts](interfaces/) | CCSDSPack templates, JSON tooling mirrors and MCU C definitions |
| [P0 mission model and generator](interfaces/model/README.md) | Authoritative JSON definitions, generation and validation |
| [Generated P0 interface reference](docs/p0-interface-reference.md) | Packet IDs and application-data layouts |
| [Approved decisions](docs/decisions.md) | Owner-approved interface and repository governance decisions |
| [P0 acceptance checklist](docs/p0-acceptance.md) | Host contract and physical integration evidence gates |

> [!IMPORTANT]
> **This repository owns the complete EXN ICD.** Component implementations may document their internal design, but they must not independently redefine APIDs, PUS service/subservice numbers, payloads, control IDs, HK layouts, events, routing semantics or recovery protocols. Interface changes start here and propagate to implementations.

## Implementation repositories

| Repository | Responsibility |
|---|---|
| [exn-gs](https://github.com/ExoSpaceLabs/exn-gs) | Ground Station and hardware-in-the-loop simulator |
| [exn-mcu-rtos](https://github.com/ExoSpaceLabs/exn-mcu-rtos) | STM32 OBC / control software |
| [exn-pi-cam](https://github.com/ExoSpaceLabs/exn-pi-cam) | Raspberry Pi 5 Camera, Antenna and platform management services |
| [exn-fpga-ai](https://github.com/ExoSpaceLabs/exn-fpga-ai) | FPGA payload-processing endpoint |

Reusable building blocks are [CCSDSPack](https://github.com/ExoSpaceLabs/CCSDSPack) (packet/PUS library, **v2.1.0** selected for new C11 OBC integration; existing GS/HIL uses v2.0.0), [HardRT](https://github.com/ExoSpaceLabs/hardrt) (STM32 runtime, **0.6.0** candidate for OBC adoption; existing OBC design documents 0.5.1), [DAS](https://github.com/Inczert/device-abstraction-stack) (device abstraction, **v0.1.0**), and optionally [SpWKit](https://github.com/ExoSpaceLabs/spwkit) (logical transport, **v0.7.0**). Their integration boundaries are described in [system architecture](docs/architecture.md). SpWKit is optional, and independent/private FPGA SpaceWire products are outside EXN scope.

The reusable-library versions are integration selections, not mission wire-format revisions or evidence that the components already consume them. See [EXN #12](https://github.com/ExoSpaceLabs/exn/issues/12) and [P0 roadmap #19](https://github.com/ExoSpaceLabs/exn/issues/19). Component repositories own their exact tested dependency pins.

## Development workflow

Topic branches target `develop` through pull requests. Promote a qualified integration baseline from `develop` to `main` through a reviewed PR. See [CONTRIBUTING.md](CONTRIBUTING.md). Architectural, protocol, dependency, governance and scope changes require owner approval before implementation.

## Current status

The **architecture and central PUS-C ICD are defined**, and the EXN-GS/HIL PUS-C integration baseline is implemented and tested. The STM32 OBC, dual-role Pi payload services and FPGA processing software still require implementation and end-to-end system validation against that contract.

The STM32H755 is an **OBC architecture demonstrator**, not a flight-qualified or radiation-tolerant spacecraft computer. Future platform functions such as AOCS/ADCS, EPS and thermal control remain under OBC authority but deliberately have no detailed implementation/interface allocation at this stage.

See [integration tracking](https://github.com/ExoSpaceLabs/exn/issues/6) for remaining component, interoperability and qualification work.

## License

Apache License 2.0. See [LICENSE](LICENSE).
