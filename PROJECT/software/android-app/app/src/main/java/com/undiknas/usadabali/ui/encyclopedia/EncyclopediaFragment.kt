package com.undiknas.usadabali.ui.encyclopedia

import android.os.Bundle
import android.view.View
import android.widget.TextView
import androidx.fragment.app.Fragment
import com.undiknas.usadabali.R

class EncyclopediaFragment : Fragment(R.layout.fragment_placeholder) {
    override fun onViewCreated(view: View, savedInstanceState: Bundle?) {
        super.onViewCreated(view, savedInstanceState)
        view.findViewById<TextView>(R.id.placeholderText).text =
            getString(R.string.encyclopedia_placeholder)
    }
}
