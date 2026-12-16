from django import forms


class CheckoutForm(forms.Form):
    customer_name = forms.CharField(max_length=120)
    email = forms.EmailField()
    address = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}))
