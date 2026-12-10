/* Exercise the installed C++ API, including the current GS/HIL v2.0 pin. */
#include <CCSDSPacket.h>
#include <PusSecondaryHeaders.h>
#include "exn_p0_fixtures.h"
#include <iostream>
#include <vector>

static bool check(const exn_fixture &f) {
    using namespace ccsds::pus::rev_c;
    const std::vector<uint8_t> wire(f.wire, f.wire + f.size);
    ccsds::Packet packet;
    packet.setPacketErrorControlMode(ccsds::PacketErrorControlMode::CRC16);
    packet.setDataFieldSize(8192u);
    const TmTailoring tm{true, {ccsds::time::Epoch::AgencyDefined,
        ccsds::time::PFieldMode::Implicit, 4u, 2u}, 0u};
    const auto parsed = f.tc ? packet.deserializeBounded<TcHeader>(wire)
                             : packet.deserializeBounded<TmHeader>(wire, tm);
    if (!f.library_valid) return !parsed;
    if (!parsed || parsed.value() != wire.size()) return false;
    if (f.tc) {
        const auto h = std::dynamic_pointer_cast<TcHeader>(packet.getSecondaryHeader());
        if (!h || h->getServiceType() != f.service || h->getServiceSubtype() != f.subservice ||
            h->getSourceId() != f.id || h->getAcknowledgementFlags() != f.flag) return false;
    } else {
        const auto h = std::dynamic_pointer_cast<TmHeader>(packet.getSecondaryHeader());
        if (!h || h->getServiceType() != f.service || h->getServiceSubtype() != f.subservice ||
            h->getDestinationId() != f.id || h->getTimeReferenceStatus() != f.flag ||
            h->getMessageTypeCounter() != f.counter || h->getTimestamp().coarse != f.coarse ||
            h->getTimestamp().fine != f.fine) return false;
    }
    const auto app_start = wire.begin() + (f.tc ? 11 : 19);
    if (packet.getApplicationDataBytes() != std::vector<uint8_t>(app_start, wire.end()-2))
        return false;
    const auto encoded = packet.serialize();
    return encoded && encoded.value() == wire;
}

int main() {
    for (const auto &f : exn_fixtures) {
        if (!check(f)) {
            std::cerr << "FAIL C++ " << f.name << '\n';
            return 1;
        }
        std::cout << "PASS C++ " << f.name << '\n';
    }
    return 0;
}
