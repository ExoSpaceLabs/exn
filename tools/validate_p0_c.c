/* Exercise the published allocation-free C11 API against fixed P0 vectors. */
#include "ccsdspack/c/ccsdspack.h"
#include "exn_p0_fixtures.h"
#include <stdio.h>
#include <string.h>

static int check(const struct exn_fixture *f) {
    ccsds_packet_view_t view;
    ccsds_status_t status = ccsds_packet_view_parse(f->wire, f->size,
        CCSDS_PACKET_ERROR_CONTROL_CRC16, NULL, &view);
    if (!f->library_valid) return status != CCSDS_STATUS_OK;
    if (status != CCSDS_STATUS_OK || view.consumed != f->size ||
        view.primary_header.apid != f->apid || view.primary_header.sequence_count != f->seq ||
        view.primary_header.type != (unsigned)f->tc ||
        view.primary_header.secondary_header_flag != 1u ||
        view.primary_header.sequence_flags != 3u || view.primary_header.version_number != 0u)
        return 0;
    uint8_t secondary[13];
    size_t written = 0;
    const size_t sec_size = f->tc ? 5u : 13u;
    if (view.data_field.size < sec_size) return 0;
    if (f->tc) {
        const ccsds_pus_c_tc_tailoring_t tailoring = {0u};
        ccsds_pus_tc_fields_t fields;
        if (ccsds_pus_c_tc_decode(view.data_field.data, sec_size, &tailoring, &fields) != CCSDS_STATUS_OK ||
            fields.service_type != f->service || fields.service_subtype != f->subservice ||
            fields.source_id != f->id || fields.acknowledgement_flags != f->flag ||
            ccsds_pus_c_tc_encode(&fields, &tailoring, secondary, sizeof(secondary), &written) != CCSDS_STATUS_OK)
            return 0;
    } else {
        const ccsds_pus_c_tm_tailoring_t tailoring = {
            1u, {CCSDS_CUC_EPOCH_AGENCY_DEFINED, CCSDS_CUC_PFIELD_IMPLICIT, 4u, 2u}, 0u};
        ccsds_pus_c_tm_fields_t fields;
        if (ccsds_pus_c_tm_decode(view.data_field.data, sec_size, &tailoring, &fields) != CCSDS_STATUS_OK ||
            fields.service_type != f->service || fields.service_subtype != f->subservice ||
            fields.destination_id != f->id || fields.time_reference_status != f->flag ||
            fields.message_type_counter != f->counter || fields.timestamp.coarse != f->coarse ||
            fields.timestamp.fine != f->fine ||
            ccsds_pus_c_tm_encode(&fields, &tailoring, secondary, sizeof(secondary), &written) != CCSDS_STATUS_OK)
            return 0;
    }
    if (written != sec_size || memcmp(secondary, view.data_field.data, sec_size)) return 0;
    ccsds_packet_data_parts_t parts = {{secondary, sec_size},
        {view.data_field.data + sec_size, view.data_field.size - sec_size}};
    ccsds_primary_header_t header = view.primary_header;
    uint16_t crc = 0;
    size_t size = 0;
    uint8_t encoded[8192];
    if (ccsds_packet_finalize_parts(&header, (uint16_t)f->seq, parts,
        CCSDS_PACKET_ERROR_CONTROL_CRC16, NULL, &crc, &size) != CCSDS_STATUS_OK ||
        size != f->size ||
        ccsds_packet_encode_parts(&header, parts, CCSDS_PACKET_ERROR_CONTROL_CRC16, crc,
            encoded, sizeof(encoded), &written) != CCSDS_STATUS_OK)
        return 0;
    return written == f->size && memcmp(encoded, f->wire, written) == 0;
}

int main(void) {
    for (size_t i = 0; i < sizeof(exn_fixtures) / sizeof(exn_fixtures[0]); ++i) {
        if (!check(&exn_fixtures[i])) {
            fprintf(stderr, "FAIL C11 %s\n", exn_fixtures[i].name);
            return 1;
        }
        printf("PASS C11 %s\n", exn_fixtures[i].name);
    }
    return 0;
}
