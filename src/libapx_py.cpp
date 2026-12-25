#include <pybind11/pybind11.h>
#include <pybind11/stl.h>
#include "libapx/event.hpp"
#include "libapx/reader.hpp"

namespace py = pybind11;

// Function to read APX and return a list of dictionaries
py::list read_apx_to_dict(const std::string& file_path) {
    py::list py_events;
    apx::Reader file(file_path);
    auto props = file.getHeader().getProperties();
    apx::Event evt;

    // Iterate through all events
    while(file >> evt) {
        py::dict py_evt;
        py_evt["event_id"] = evt.getID();
        py::list py_records;

        // Process each record within the event
        for(const auto& record : evt.getRecords()) {
            py::dict py_record;
            for(const auto& prop : props) {
                // Attempt to extract the property as a string for simplicity
                // In a real implementation, you'd check the variant type (int, float, etc.)
                try {
                    py_record[prop.c_str()] = record.printProperty(prop);
                } catch(...) {
                    // Ignore missing properties
                }
            }
            py_records.append(py_record);
        }
        py_evt["records"] = py_records;
        py_events.append(py_evt);
    }
    return py_events;
}

PYBIND11_MODULE(pyapx, m) {
    m.doc() = "Python bindings for libapx";
    m.def("read_apx", &read_apx_to_dict, "Read an APX file into a Python list of dicts");
}