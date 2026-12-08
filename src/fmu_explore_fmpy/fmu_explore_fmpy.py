"""The module provide a simplified interaction with FMPy useful for Jupyter notebook"""

# Module: fmu_explore_fmpy
# Author: Jan Peter Axelsson
# License:  GNU GENERAL PUBLIC LICENSE Version 3, 29 June 2007
# ------------------------------------------------------------------------------------------------------------------
# 2026-09-02 - Created - start from fmu_explore_pyfmi ver 1.1.4 and now call it ver 1.1.5
# 2026-09-02 - Before a script 1.0.3 dated 2026-03-26 and originates likely 2023-02-11
# 2026-09-03 - Changed to model_description, corrected arguments for functions
# 2026-09-04 - Fixes of model_get etc, disp(), describe_general(), while simu() remains to be fixed also model_get
# 2026-09-07 - Another fix of disp() and a couple of fixes for model_get - self.sim_res and self_start_values
# 2026-09-08 - Fixed a model.get... to model_get... in describe_general()
# 2026-09-09 - Introduce function to only have toml-file version in the module, but keep the ver 1.1.6
# 2026-09-09 - Made prevFinalTime a self-parameter in the class instead of a global parameter from setup-file
# 2026-09-09 - To simu() added the function self.model_get() to the context for eval() useful in some plots
# 2026-09-10 - Added to simu() the return of sim_res to handle one test application and now call it ver 1.1.7
# 2026-09-10 - I corrected the code system_info() so that now scipy version can read although installed late
# 2026-09-12 - Moved defintion of stateValue from setup to the init-file
# 2026-09-12 - Taka away the possilibyt sim_res = simu() since you need other times remember ; to silence output
# 2026-09-17 - Do not reimport version, class docstring, import itertools, zipfile, importlib before numy
# 2026-09-18 - Change type() to isinstance()
# 2026-09-21 - Changed indentation from 3 spaces to 4 and some more changes to comply with the Python standard
# 2026-09-21 - Added docstrings to some functions. Took away in par() the variable index since not used
# 2026-09-21 - Simplified the code for iteration over kwarg in par() and init()
# 2026-09-21 - Simplified the code for iteration over variables in describe_parts()
# 2026-11-10 - Corrected the initial update of the dictionary stateValue
# 2026-12-05 - Changed timeDiscreteStates to time_discrete_states
# 2026-12-08 - Chabged model_description to model - as for PyFMI and OMSimulator in this package
# 2026-12-08 - Include component_list_minimum as parameter to class
# 2026-12-08 - Modified dscribe_parts() by eliminating component_list parameter
# ------------------------------------------------------------------------------------------------------------------

import platform
import zipfile
from itertools import cycle
from importlib.metadata import version, PackageNotFoundError

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.image as img
import pandas as pd

from fmpy import simulate_fmu
from fmpy import read_model_description
import fmpy as fmpy


def empty_function(*args, **kwargs):
    """Just an empty function to handle external_function as argument for the class."""

    return None


class AdaptWith:
    """The class parameters essentially adapt the functions to the
    context of the application."""

    # Set the actual variables associated with the application given
    def __init__(
        self,
        parValue,
        parLocation,
        parCheck,
        keyVariables,
#        model,
        fmu_model,
        fmu_process_diagram,
        component_list_minimum,
        MSL_usage,
        MSL_version,
        BPL_version,
        options,
        simulationTime,
        time_discrete_states,
        diagrams,
        ax,
        lines,
        external_function=empty_function,
    ):

        # Define self variables
        self.parValue = parValue
        self.parLocation = parLocation
        self.parCheck = parCheck
        self.keyVariables = keyVariables
#        self.model_description = model
        self.fmu_model = fmu_model
        self.fmu_process_diagram = fmu_process_diagram
        self.component_list_minimum = component_list_minimum
        self.MSL_usage = MSL_usage
        self.MSL_version = MSL_version
        self.BPL_version = BPL_version
        self.options = options
        self.simulationTime = simulationTime
        self.time_discrete_states = time_discrete_states

        self.diagrams = diagrams
        self.ax = ax
        self.lines = lines
        self.external_function = external_function
        self.start_values = None
        self.sim_res = None
        self.t = None
        self.prevFinalTime = 0
        
        # Create model (or model:_description) from the link fmu_model: 
        self.model = read_model_description(self.fmu_model)

        # Create stateValue that later will be used to store final state and used for initialization in 'cont':
        stateValue = {}
        stateValue = {
            variable.derivative.name: None
            for variable in self.model.modelVariables
            if variable.derivative is not None
        }
        stateValue.update(self.time_discrete_states)
        self.stateValue = stateValue

        stateValueInitial = {}
        for key in self.stateValue.keys():
            if not key[-1] == "]":
                if key[-3:] == "I.y":
                    stateValueInitial[key] = key[:-10] + "I_start"
                elif key[-3:] == "D.x":
                    stateValueInitial[key] = key[:-10] + "D_start"
                else:
                    stateValueInitial[key] = key + "_start"
            elif key[-3] == "[":
                stateValueInitial[key] = key[:-3] + "_start" + key[-3:]
            elif key[-4] == "[":
                stateValueInitial[key] = key[:-4] + "_start" + key[-4:]
            elif key[-5] == "[":
                stateValueInitial[key] = key[:-5] + "_start" + key[-5:]
            else:
                print("The state vector has more than 1000 states")
                break

        self.stateValueInitial = stateValueInitial

        stateValueInitialLoc = {}
        for value in stateValueInitial.values():
            stateValueInitialLoc[value] = value

        self.stateValueInitialLoc = stateValueInitialLoc

    # ---------------------------------------------------------------------------------------------

    def readParValue(self, file, sheet):
        """Read parameter short names and values from an Excel-file from 
        defined sheet. For use in the notebook! Return a dictionary."""

        parValue = self.parValue

        parValue_local = {}
        table = pd.ExcelFile(file).parse(sheet)
        for k in list(range(len(table))):
            parValue_local[table["Par"][k]] = table["Value"][k]
        parValue.update(parValue_local)


    def readParLocation(self, file, sheets):
        """Read parameter short and long names from an Excel-file sheet by sheet. 
        For use in the notebook! Return a dictionary."""

        parLocation = self.parLocation

        parLocation_local = {}
        for sheet in sheets:
            table = pd.ExcelFile(file).parse(sheet)
            for k in list(range(len(table))):
                parLocation_local[table["Par"][k]] = table["Location"][k]
        parLocation.update(parLocation_local)


    def par(self, *x, **x_kwarg):
        """Set parameter values if available in the predefined dictionary parValue."""

        parValue = self.parValue
        parCheck = self.parCheck

        x_kwarg.update(*x)
        x_temp = {}
        for key in x_kwarg:
            if key in parValue:
                x_temp.update({key: x_kwarg[key]})
            else:
                print(
                    "Error:",
                    key,
                    "- seems not an accessible parameter - check the spelling",
                )
        parValue.update(x_temp)

        parErrors = [requirement for requirement in parCheck if not eval(requirement)]
        if not parErrors == []:
            print("Error - the following requirements do not hold:")
            for item in enumerate(parErrors):
                print(item)


    def init(self, *x, **x_kwarg):
        """Set initial values of the state variables. The name should contain string '_start' 
        to be accepted. The function can handle general parameter string location names 
        if entered as a dictionary."""

        parValue = self.parValue

        x_kwarg.update(*x)
        x_init = {}
        for key in x_kwarg:
            if "_start" in key:
                x_init.update({key: x_kwarg[key]})
            else:
                print(
                    "Error:",
                    key,
                    "- seems not an initial value, use par() instead - check the spelling",
                )
        parValue.update(x_init)


    def model_get(self, parLoc):
        """Function corresponds to pyfmi model.get() but returns just a value and not a list"""

        #model_description = read_model_description(self.fmu_model)
        model = self.model

        #      model_description = self.model_description
        sim_res = self.sim_res
        start_values = self.start_values

        par_var = model.modelVariables
        for k in range(len(par_var)):
            if par_var[k].name == parLoc:
                try:
                    if (par_var[k].causality in ["local"]) & (
                        par_var[k].variability in ["constant"]
                    ):
                        value = float(par_var[k].start)
                    elif par_var[k].causality in ["parameter"]:
                        value = float(par_var[k].start)
                    elif par_var[k].causality in ["calculatedParameter"]:
                        value = float(sim_res[par_var[k].name][0])
                    elif par_var[k].name in start_values.keys():
                        value = start_values[par_var[k].name]
                    elif par_var[k].variability == "continuous":
                        try:
                            timeSeries = sim_res[par_var[k].name]
                            value = float(timeSeries[-1])
                        except (AttributeError, ValueError):
                            value = None
                            print("Variable not logged")
                    else:
                        value = None
                except NameError:
                    print("Error: Information available after first simulation")
                    value = None
        return value


    def model_get_variable_description(self, parLoc):
        """Function corresponds to pyfmi model.get_variable_description() but returns just a value and not a list"""

        #model_description = read_model_description(self.fmu_model)

        par_var = self.model.modelVariables
        value = [x.description for x in par_var if parLoc in x.name]
        return value[0]


    def model_get_variable_unit(self, parLoc):
        """Function corresponds to pyfmi model.get_variable_unit() but returns just a value and not a list"""

        #model_description = read_model_description(self.fmu_model)

        par_var = self.model.modelVariables
        value = [x.unit for x in par_var if parLoc in x.name]
        return value[0]


    def disp(self, name="", decimals=3, mode="short"):
        """Display intial values and parameters in the model that include "name" and 
        is in parLocation list. Note, it does not take the value from the dictionary par 
        but from the model."""

        parValue = self.parValue
        parLocation = self.parLocation

        def dict_reverser(d):
            """Simply reverse the dictionary. A help function."""           

            seen = set()
            return {v: k for k, v in d.items() if v not in seen or seen.add(v)}

        if mode in ["short"]:
            k = 0
            for Location in [parLocation[k] for k in parValue.keys()]:
                if name in Location:
                    if not isinstance(self.model_get(Location), np.bool_):
                        print(
                            dict_reverser(parLocation)[Location],
                            ":",
                            np.round(self.model_get(Location), decimals),
                        )
                    else:
                        print(
                            dict_reverser(parLocation)[Location],
                            ":",
                            self.model_get(Location),
                        )
                else:
                    k = k + 1
            if k == len(parLocation):
                for parName in parValue.keys():
                    if name in parName:
                        if not isinstance(self.model_get(Location), np.bool_):
                            print(
                                parName,
                                ":",
                                np.round(
                                    self.model_get(parLocation[parName]), decimals
                                ),
                            )
                        else:
                            print(parName, ":", self.model_get(parLocation[parName])[0])

        if mode in ["long", "location"]:
            k = 0
            for Location in [parLocation[k] for k in parValue.keys()]:
                if name in Location:
                    if not isinstance(self.model_get(Location), np.bool_):
                        print(
                            Location,
                            ":",
                            dict_reverser(parLocation)[Location],
                            ":",
                            np.round(self.model_get(Location), decimals),
                        )
                else:
                    k = k + 1
            if k == len(parLocation):
                for parName in parValue.keys():
                    if name in parName:
                        if not isinstance(self.model_get(Location), np.bool_):
                            print(
                                parLocation[parName],
                                ":",
                                dict_reverser(parLocation)[Location],
                                ":",
                                parName,
                                ":",
                                np.round(
                                    self.model_get(parLocation[parName]), decimals
                                ),
                            )


    def setPen(self, lines_new):
        """Set the list of maximally four pens for the diagram."""

        self.lines = lines_new


    def resetPen(self):
        """Set the pen to the first one in the list."""

        self.linecycler = cycle(self.lines)


    def show(self):
        """Show diagrams chosen by newplot() and stored in sim_res last simulation."""

        diagrams = self.diagrams
        ax = self.ax
        linecycler = self.linecycler
        t = self.t
        sim_res = self.sim_res
        external_function = self.external_function

        # Plot pen
        linetype = next(linecycler)

        # Plot diagrams
        context = locals().copy()
        context[self.external_function.__name__] = self.external_function
        for command in diagrams:
            eval(command, {}, context)


    def simu(self, simulationTime=None, mode="Initial", options=None):
        """Simulation of the model. The given intial values and parameters are given in parValue 
        and given before. The plot window is also setup before."""

        if simulationTime is None:
            simulationTime = self.simulationTime

        if options is None:
            options = self.options

        diagrams = self.diagrams
        ax = self.ax
        linecycler = self.linecycler
        time_discrete_states = self.time_discrete_states
        stateValue = self.stateValue
        stateValueInitial = self.stateValueInitial
        stateValueInitialLoc = self.stateValueInitialLoc
        keyVariables = self.keyVariables
        parValue = self.parValue
        parLocation = self.parLocation
        fmu_model = self.fmu_model
        #model_description = read_model_description(fmu_model)
        model = self.model
        prevFinalTime = self.prevFinalTime
        external_function = self.external_function

        # Simulation flag
        simulationDone = False

        # Internal help function to extract variables to be stored
        def extract_variables(diagrams):
            """Extract variables that should be logged during simulation. A help function. """

            output = []
            variables = [
                v for v in model.modelVariables if v.causality == "local"
            ]

            for j in range(len(diagrams)):
                for k in range(len(variables)):
                    if variables[k].name in diagrams[j]:
                        output.append(variables[k].name)
            return output

        # Run simulation
        if mode in ["Initial", "initial", "init"]:

            start_values = {parLocation[k]: parValue[k] for k in parValue.keys()}
            stateValueInitial = self.stateValueInitial
            stateValueInitialLoc = self.stateValueInitialLoc

            # Simulate
            sim_res = simulate_fmu(
                filename=fmu_model,
                validate=False,
                start_time=0,
                stop_time=simulationTime,
                output_interval=simulationTime / options["NCP"],
                record_events=True,
                start_values=start_values,
                fmi_call_logger=None,
                output=list(
                    set(
                        extract_variables(diagrams)
                        + list(stateValue.keys())
                        + keyVariables
                    )
                ),
            )
            self.start_values = start_values
            self.sim_res = sim_res
            self.t = sim_res["time"]
            simulationDone = True

        elif mode in ["Continued", "continued", "cont"]:

            if self.prevFinalTime == 0:
                print("Error: Simulation is first done with default mode = init'")

            else:
                # Update parValueMod and create parLocationMod
                parValueRed = parValue.copy()
                parLocationRed = parLocation.copy()
                for key in parValue.keys():
                    if parLocation[key] in stateValueInitial.values():
                        del parValueRed[key]
                        del parLocationRed[key]
                parLocationMod = dict(
                    list(parLocationRed.items()) + list(stateValueInitialLoc.items())
                )

                # Create parValueMod and parLocationMod
                parValueMod = dict(
                    list(parValueRed.items())
                    + [
                        (stateValueInitial[key], stateValue[key])
                        for key in stateValue.keys()
                    ]
                )

                start_values = {
                    parLocationMod[k]: parValueMod[k] for k in parValueMod.keys()
                }

                # Simulate
                sim_res = simulate_fmu(
                    filename=fmu_model,
                    validate=False,
                    start_time=prevFinalTime,
                    stop_time=prevFinalTime + simulationTime,
                    output_interval=simulationTime / options["NCP"],
                    record_events=True,
                    start_values=start_values,
                    fmi_call_logger=None,
                    output=list(
                        set(
                            extract_variables(diagrams)
                            + list(stateValue.keys())
                            + keyVariables
                        )
                    ),
                )
                self.start_values = start_values
                self.sim_res = sim_res
                self.t = sim_res["time"]
                simulationDone = True
        else:

            print("Error: Simulation mode not correct")

        if simulationDone:

            # Extract data
            t = self.t

            # Plot diagrams from simulation
            linetype = next(linecycler)
            context = locals().copy()
            context[self.external_function.__name__] = self.external_function
            context[self.model_get.__name__] = self.model_get

            for command in diagrams:
                eval(command, {}, context)

            # Store final state values in stateValue:
            for key in list(stateValue.keys()):
                stateValue[key] = self.model_get(key)

            # Store time from where simulation will start next time
            self.prevFinalTime = sim_res["time"][-1]

        else:
            print("Error: No simulation done")


    def describe_parts(self):
        """List model parts of the combined system."""

        model = self.model
        component_list = self.component_list_minimum.copy()

        def model_component(variable_name):
            i = 0
            name = ""
            finished = False
            if not variable_name[0] == "_":
                while not finished:
                    name = name + variable_name[i]
                    if i == len(variable_name) - 1:
                        finished = True
                    elif variable_name[i + 1] in [".", "("]:
                        finished = True
                    else:
                        i = i + 1
            if name in [
                "der",
                "temp_1",
                "temp_2",
                "temp_3",
                "temp_4",
                "temp_5",
                "temp_6",
                "temp_7",
            ]:
                name = ""
            return name

        variables = [v.name for v in model.modelVariables]

        for i, name in enumerate(variables):
            component = model_component(variables[i])
            if (component not in component_list) & (
                component
                not in [
                    "",
                    "BPL",
                    "Customer",
                    "today[1]",
                    "today[2]",
                    "today[3]",
                    "temp_2",
                    "temp_3",
                ]
            ):
                component_list.append(component)

        print(sorted(component_list, key=str.casefold))


    def describe_MSL(self):
        """List MSL version and components used."""

        MSL_usage = self.MSL_usage
        print("MSL:", MSL_usage)


    def describe_general(self, name, decimals):
        """Describe time, process, parameters and variables in the Modelica code."""

        parLocation = self.parLocation
        fmu_model = self.fmu_model

        if name == "time":
            description = "Time"
            unit = "h"
            print(description, "[", unit, "]")

        elif name == "process":
            print(self.model.description)

        elif name in parLocation.keys():
            description = self.model_get_variable_description(parLocation[name])
            value = self.model_get(parLocation[name])
            try:
                unit = self.model_get_variable_unit(parLocation[name])
            except FMUException:
                unit = ""
            if unit == "":
                if not isinstance(value, np.bool_):
                    print(description, ":", np.round(value, decimals))
                else:
                    print(description, ":", value)
            if value is not None:
                print(description, ":", np.round(value, decimals), "[", unit, "]")

        else:
            description = model_get_variable_description(name)
            value = self.model_get(name)
            try:
                unit = self.model_get_variable_unit(name)
            except FMUException:
                unit = ""
            if unit == "":
                if not isinstance(value, np.bool_):
                    print(description, ":", np.round(value, decimals))
                else:
                    print(description, ":", value)
            else:
                print(description, ":", np.round(value, decimals), "[", unit, "]")


    def process_diagram(self):
        """Plot the process diagram."""

        fmu_model = self.fmu_model
        fmu_process_diagram = self.fmu_process_diagram

        try:
            process_diagram = zipfile.ZipFile(fmu_model, "r").open(
                "documentation/processDiagram.png"
            )
        except KeyError:
            print("No processDiagram.png file in the FMU, but try the file on disk.")
            process_diagram = fmu_process_diagram
        try:
            plt.imshow(img.imread(process_diagram))
            plt.axis("off")
            plt.show()
        except FileNotFoundError:
            print("And no such file on disk either")


    def FMU_explore_info(self):
        """Describe briefly teh FMU_explore commands."""
       
        print()
        print("Model for the process has been setup. Key commands:")
        print(" - par()       - change of parameters and initial values")
        print(" - init()      - change initial values only")
        print(" - simu()      - simulate and plot")
        print(" - newplot()   - make a new plot")
        print(" - show()      - show plot from previous simulation")
        print(
            " - disp()      - display parameters and initial values from the last simulation"
        )
        print(
            " - describe()  - describe culture, broth, parameters, variables with values/units"
        )
        print()
        print(
            "Note that both disp() and describe() takes values from the last simulation"
        )
        print("and the command process_diagram() brings up the main configuration")
        print()
        print("Brief information about a command by help(), eg help(simu)")
        print("Key system information is listed with the command system_info()")


    def system_info(self):
        """Describe system information."""

        MSL_version = self.MSL_version
        BPL_version = self.BPL_version
        fmu_model = self.fmu_model
        model = self.model

        constants = [
            v for v in model.modelVariables if v.causality == "local"
        ]

        print()
        print("System information")
        print(" -OS:", platform.system())
        print(" -Python:", platform.python_version())
        try:
            print(" -Scipy:", version("scipy"))
        except PackageNotFoundError:
            print(" -Scipy: not installed in the notebook")
        print(" -FMPy:", version("fmpy"))
        print(" -FMU by:", model.generationTool)
        print(" -FMI:", model.fmiVersion)
        if model.modelExchange is None:
            print(" -Type: CS")
        else:
            print(" -Type: ME")
        print(" -Name:", model.modelName)
        print(" -Generated:", model.generationDateAndTime)
        print(" -MSL:", MSL_version)
        print(" -Description:", BPL_version)
        print(" -Interaction: FMU_explore version", version("FMU_explore"))


    def SDG(self, explanation=False):
        """Explanation of the SDG and its history."""

        if explanation:
            print('"Soli Deo Gloria"')
            print(' It is latin and means "To the honour of God".')
            print(" The great composer Johan Sebastian Bach", 
                  " used to end his compositions with this small remark SDG.")
            print(" And I like to do that too :).")
