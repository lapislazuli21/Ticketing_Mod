from abc import ABC, abstractmethod
from typing import Dict, Any

class PrinterDriver(ABC):
    """
    Abstract Base Class defining the contract for all printer drivers.
    Any new printer integration (Serial, USB, Spooler, Network) must subclass this.
    """
    
    @abstractmethod
    def connect(self, config: Dict[str, Any]) -> bool:
        """
        Initialize the connection to the printer.
        Returns True if successful, False otherwise.
        """
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """
        Safely disconnect from the printer and release resources.
        """
        pass

    @abstractmethod
    def write(self, data: bytes) -> bool:
        """
        Write raw bytes to the printer (typically ESC/POS binary stream).
        """
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """
        Return True if the connection is active and stable.
        """
        pass

    @abstractmethod
    def get_status(self) -> Dict[str, Any]:
        """
        Retrieve diagnostic status information for this driver.
        """
        pass
