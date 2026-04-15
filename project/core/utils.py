from datetime import date, datetime

def calculate_age(born):
    """
    Calculate age from birthday.
    
    Args:
        born (date or datetime): The birthday date object
        
    Returns:
        int: The calculated age, or None if born is invalid
    """
    if not born:
        return None
        
    today = date.today()
    
    # Handle both date and datetime objects
    if isinstance(born, datetime):
        born = born.date()
        
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))
